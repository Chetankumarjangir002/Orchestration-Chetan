"""
SOLUTION 2: Proper CrewAI Agent Orchestration
This approach makes agents ACTUALLY call tools by:
1. Explicit tool names in task descriptions
2. Detailed parameters in task descriptions
3. Clear expected outputs with file paths
4. Input data passed through task context
"""


def _run_complete_workflow(self, client_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run complete workflow with PROPER CrewAI agent orchestration
    Agents will ACTUALLY execute tools with explicit instructions

    This generates everything needed for a client:
    - Tax package (forms + cover letter)
    - Engagement letter

    Required client_data fields:
    - client_name: str
    - excel_path: str
    - draft_type: str
    - tax_year: str
    - completion_date: str
    - form_paths: dict (optional)
    - signature_path: str (optional)
    - client_type: str
    - firm_type: str
    - output_format: str
    """
    logger.info("Initializing COMPLETE workflow with CrewAI orchestration...")

    try:
        # Create all agents
        coordinator = create_workflow_coordinator_agent(self.llm)
        data_analyzer = create_client_data_analyzer_agent(self.llm)
        package_generator = create_tax_package_generator_agent(self.llm)
        engagement_generator = create_engagement_letter_generator_agent(self.llm)
        quality_reviewer = create_document_quality_reviewer_agent(self.llm)
        package_assembler = create_package_assembler_agent(self.llm)

        # Extract data for task descriptions
        client_name = client_data.get('client_name')
        excel_path = client_data.get('excel_path')
        draft_type = client_data.get('draft_type')
        tax_year = client_data.get('tax_year')
        completion_date = client_data.get('completion_date')
        form_paths = client_data.get('form_paths', {})
        client_type = client_data.get('client_type')
        firm_type = client_data.get('firm_type')
        output_format = client_data.get('output_format', 'word')

        # Format form paths for task description
        form_paths_str = ', '.join([f"{k}: {v}" for k, v in form_paths.items()])

        # =================================================================
        # Task 1: Coordinate workflow
        # =================================================================
        task_coordinate = Task(
            description=f'''Coordinate complete tax processing workflow.

            Client: {client_name}

            Required outputs:
            1. Tax Package ({draft_type} for tax year {tax_year})
            2. Engagement Letter ({client_type} type, {firm_type} firm)

            Plan the execution sequence:
            - Data validation first
            - Tax package generation (cover letter + forms)
            - Engagement letter generation (can run parallel)
            - Quality review after generation
            - Final assembly

            Report a clear execution plan with sequence and timing.''',
            expected_output='''Workflow coordination plan with:
            - Step-by-step execution sequence
            - Parallel task opportunities
            - Estimated time for each phase
            - Resource allocation
            - Risk factors and mitigation''',
            agent=coordinator
        )

        # =================================================================
        # Task 2: Analyze and validate data
        # =================================================================
        task_analyze = Task(
            description=f'''Validate ALL client data for complete workflow.

            Tax Package Data:
            - Client: {client_name}
            - Excel: {excel_path}
            - Draft: {draft_type}
            - Tax Year: {tax_year}
            - Completion: {completion_date}
            - Forms: {form_paths_str if form_paths else "None provided"}

            Engagement Letter Data:
            - Client Type: {client_type}
            - Firm: {firm_type}
            - Format: {output_format}

            Check:
            1. All file paths exist and are accessible
            2. Client name is properly formatted
            3. All dates are valid
            4. Required data fields are present
            5. Templates and assets are available

            Report comprehensive validation with PASS/FAIL for each check.''',
            expected_output='''Complete data validation report:
            - Tax package data: PASS/FAIL with details
            - Engagement letter data: PASS/FAIL with details
            - Missing files or data (if any)
            - Overall readiness: READY/NOT READY
            - Critical issues requiring attention''',
            agent=data_analyzer,
            context=[task_coordinate]
        )

        # =================================================================
        # Task 3: Generate Tax Package (EXPLICIT TOOL CALL)
        # =================================================================
        task_generate_package = Task(
            description=f'''YOU MUST CALL THE TOOL to generate tax package.

            ⚠️ CRITICAL: You MUST use the generate_tax_package_tool function.
            DO NOT just describe what should happen - ACTUALLY EXECUTE THE TOOL!

            Call generate_tax_package_tool with these exact parameters:
            - excel_path: "{excel_path}"
            - client_name: "{client_name}"
            - draft_type: "{draft_type}"
            - tax_year: "{tax_year}"
            - form_paths: "{form_paths_str if form_paths else '{}'}"

            The tool will:
            1. Generate cover letter (DOCX and PDF)
            2. Process tax forms (if provided)
            3. Return file paths

            YOU MUST CALL THE TOOL NOW - not later, not "should be done", NOW!

            After calling the tool, report the actual file paths that were generated.''',
            expected_output='''Tax package generation ACTUAL RESULTS:
            - Cover letter DOCX path: [actual file path]
            - Cover letter PDF path: [actual file path]
            - Form 990 path: [actual file path if processed]
            - Form 199 path: [actual file path if processed]
            - Form RRF-1 path: [actual file path if processed]
            - Generation status: SUCCESS/FAILED
            - Any errors encountered''',
            agent=package_generator,
            context=[task_analyze]
        )

        # =================================================================
        # Task 4: Generate Engagement Letter (EXPLICIT TOOL CALL)
        # =================================================================
        task_generate_engagement = Task(
            description=f'''YOU MUST CALL THE TOOL to generate engagement letter.

            ⚠️ CRITICAL: You MUST use the generate_engagement_letters_tool function.
            DO NOT just describe what should happen - ACTUALLY EXECUTE THE TOOL!

            Call generate_engagement_letters_tool with these exact parameters:
            - excel_path: "{excel_path}"
            - client_type: "{client_type}"
            - firm_type: "{firm_type}"
            - output_format: "{output_format}"

            The tool will:
            1. Process Excel file
            2. Generate engagement letters for all clients
            3. Return file paths and manifest

            YOU MUST CALL THE TOOL NOW - not later, not "should be done", NOW!

            After calling the tool, report the actual file paths that were generated.''',
            expected_output='''Engagement letter generation ACTUAL RESULTS:
            - Number of letters generated: [number]
            - Output directory: [actual directory path]
            - Client files: [list of actual file paths]
            - Manifest path: [actual manifest path]
            - Generation status: SUCCESS/FAILED
            - Any errors encountered''',
            agent=engagement_generator,
            context=[task_analyze]
        )

        # =================================================================
        # Task 5: Quality Review
        # =================================================================
        task_review = Task(
            description=f'''Review ALL generated documents for quality.

            Review the ACTUAL FILES that were generated in the previous tasks:
            1. Tax Package files (cover letter + forms)
            2. Engagement letter files

            Check for:
            - Client name consistency: "{client_name}" appears correctly
            - Date accuracy: {completion_date} for tax package
            - Proper formatting and branding
            - All required sections present
            - Professional appearance
            - No template placeholders remaining

            Provide detailed quality assessment with specific issues found.''',
            expected_output='''Complete quality review:
            - Tax package quality: PASS/FAIL with specific findings
            - Engagement letter quality: PASS/FAIL with specific findings
            - Client name consistency: PASS/FAIL
            - Date accuracy: PASS/FAIL
            - Overall professionalism: EXCELLENT/GOOD/NEEDS_WORK
            - Specific issues found: [list]
            - Recommendations for improvement: [list]''',
            agent=quality_reviewer,
            context=[task_generate_package, task_generate_engagement]
        )

        # =================================================================
        # Task 6: Assemble Final Package
        # =================================================================
        task_assemble = Task(
            description=f'''Assemble COMPLETE deliverable package for {client_name}.

            Collect ALL generated files from previous tasks:
            - Tax package files (from task_generate_package)
            - Engagement letter files (from task_generate_engagement)

            Create organized package:
            1. Create master folder: "{client_name.replace(' ', '_')}_Complete_Package_{datetime.now().strftime('%Y%m%d')}"
            2. Create subfolders:
               - Tax_Package/
               - Engagement_Letters/
            3. Copy all files to appropriate folders
            4. Create master manifest with:
               - All file paths
               - File sizes
               - Generation timestamps
               - Quality review summary
            5. Create summary document

            Report the complete package structure and location.''',
            expected_output='''Complete package assembly:
            - Master package path: [actual folder path]
            - Package structure: [folder tree]
            - Total files included: [number]
            - Total package size: [size in MB]
            - Manifest path: [actual path]
            - Summary document path: [actual path]
            - Package ready for delivery: YES/NO''',
            agent=package_assembler,
            context=[task_generate_package, task_generate_engagement, task_review]
        )

        # =================================================================
        # Create and Execute Crew
        # =================================================================
        crew = Crew(
            agents=[coordinator, data_analyzer, package_generator,
                    engagement_generator, quality_reviewer, package_assembler],
            tasks=[task_coordinate, task_analyze, task_generate_package,
                   task_generate_engagement, task_review, task_assemble],
            verbose=True,
            memory=False,  # Disable memory for cleaner execution
            cache=False  # Disable cache to ensure fresh execution
        )

        logger.info("=" * 70)
        logger.info("EXECUTING CREW...")
        logger.info("=" * 70)

        result = crew.kickoff()

        logger.info("\n" + "=" * 70)
        logger.info("COMPLETE WORKFLOW FINISHED")
        logger.info("=" * 70)

        return {
            'workflow_type': 'complete',
            'client_name': client_name,
            'draft_type': draft_type,
            'client_type': client_type,
            'firm_type': firm_type,
            'result': str(result),  # Crew result is a string
            'timestamp': datetime.now().isoformat(),
            'success': True
        }

    except Exception as e:
        logger.error(f"Error in complete workflow: {e}", exc_info=True)

        logger.info("\n" + "=" * 70)
        logger.info("COMPLETE WORKFLOW FAILED")
        logger.info("=" * 70)
        logger.error(f"Error: {str(e)}")

        return {
            'workflow_type': 'complete',
            'client_name': client_data.get('client_name'),
            'result': {'error': str(e)},
            'timestamp': datetime.now().isoformat(),
            'success': False
        }