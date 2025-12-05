"""
SOLUTION 1: Direct Tool Calls (Bypass Agents Entirely)
This is the SIMPLEST and most RELIABLE approach
Consistent with your existing tax_package and engagement_letter workflows
"""


def _run_complete_workflow(self, client_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run complete workflow with DIRECT tool calls
    No agents, no tasks, no orchestration - just sequential tool execution

    This generates everything needed for a client:
    - Tax package (forms + cover letter)
    - Engagement letter

    Required client_data fields:
    - client_name: str
    - excel_path: str (for cover letter)
    - draft_type: str
    - tax_year: str
    - completion_date: str
    - form_paths: dict (optional)
    - signature_path: str (optional)
    - client_type: str (for engagement letter)
    - firm_type: str
    - output_format: str
    """
    logger.info("Initializing COMPLETE workflow (Direct Tool Calls)...")

    try:
        # Import both tools directly
        from tools.tax_tools import TaxPackageGeneratorTool, EngagementLetterGeneratorTool

        tax_tool = TaxPackageGeneratorTool()
        engagement_tool = EngagementLetterGeneratorTool()

        logger.info("=" * 70)
        logger.info("STEP 1: VALIDATING INPUT DATA")
        logger.info("=" * 70)

        # Validate inputs
        client_name = client_data.get('client_name')
        excel_path = client_data.get('excel_path')
        draft_type = client_data.get('draft_type')
        tax_year = client_data.get('tax_year')
        completion_date = client_data.get('completion_date')
        form_paths = client_data.get('form_paths', {})
        signature_path = client_data.get('signature_path')

        client_type = client_data.get('client_type')
        firm_type = client_data.get('firm_type')
        output_format = client_data.get('output_format', 'word')

        if not client_name:
            raise ValueError("Client name is required")
        if not excel_path or not os.path.exists(excel_path):
            raise FileNotFoundError(f"Excel file not found: {excel_path}")

        logger.info(f"✓ Client: {client_name}")
        logger.info(f"✓ Excel file: {excel_path}")
        logger.info(f"✓ Draft type: {draft_type}")
        logger.info(f"✓ Tax year: {tax_year}")
        logger.info(f"✓ Client type: {client_type}")
        logger.info(f"✓ Firm: {firm_type}")

        # =================================================================
        # STEP 2: Generate Tax Package
        # =================================================================
        logger.info("\n" + "=" * 70)
        logger.info("STEP 2: GENERATING TAX PACKAGE")
        logger.info("=" * 70)

        # Generate cover letter
        cover_result = tax_tool.generate_cover_letter(
            excel_path=excel_path,
            client_name=client_name,
            draft_type=draft_type,
            tax_year=tax_year,
            output_format='both'
        )

        logger.info("✓ Tax package cover letter generated:")
        for format_type, path in cover_result['files'].items():
            logger.info(f"  • {format_type.upper()}: {path}")

        result = {
            'client_name': client_name,
            'files': {
                'tax_package': {
                    'cover_letter': cover_result['files']
                }
            }
        }

        # Process tax forms if provided
        if form_paths:
            logger.info("\n" + "=" * 70)
            logger.info("STEP 3: PROCESSING TAX FORMS")
            logger.info("=" * 70)

            forms_result = tax_tool.process_tax_forms(
                form_paths=form_paths,
                client_name=client_name,
                draft_type=draft_type,
                completion_date=completion_date,
                signature_path=signature_path
            )

            result['files']['tax_package']['tax_forms'] = forms_result['processed_forms']

            logger.info("✓ Tax forms processed:")
            for form_type, path in forms_result['processed_forms'].items():
                logger.info(f"  • {form_type}: {path}")

        # =================================================================
        # STEP 4: Generate Engagement Letter
        # =================================================================
        logger.info("\n" + "=" * 70)
        logger.info("STEP 4: GENERATING ENGAGEMENT LETTER")
        logger.info("=" * 70)

        engagement_result = engagement_tool.generate_engagement_letters(
            excel_path=excel_path,
            client_type=client_type,
            firm_type=firm_type,
            output_format=output_format
        )

        logger.info(f"✓ Generated {len(engagement_result['generated_files'])} engagement letter(s)")
        logger.info(f"✓ Output directory: {engagement_result['output_directory']}")

        for file_info in engagement_result['generated_files']:
            logger.info(f"  • {file_info['client_name']}: {file_info['path']}")

        result['files']['engagement_letters'] = {
            'output_directory': engagement_result['output_directory'],
            'files': engagement_result['generated_files'],
            'manifest': engagement_result['manifest_path']
        }

        # =================================================================
        # STEP 5: Open Output Folders
        # =================================================================
        logger.info("\n" + "=" * 70)
        logger.info("STEP 5: OPENING OUTPUT FOLDERS")
        logger.info("=" * 70)

        import subprocess
        import platform

        # Open tax package folder
        if cover_result['files']:
            first_file = list(cover_result['files'].values())[0]
            tax_package_dir = os.path.dirname(first_file)

            if platform.system() == 'Windows':
                os.startfile(tax_package_dir)
            elif platform.system() == 'Darwin':
                subprocess.run(['open', tax_package_dir])
            else:
                subprocess.run(['xdg-open', tax_package_dir])

            logger.info(f"✓ Opened tax package folder: {tax_package_dir}")

        # Open engagement letter folder
        engagement_dir = engagement_result['output_directory']
        if platform.system() == 'Windows':
            os.startfile(engagement_dir)
        elif platform.system() == 'Darwin':
            subprocess.run(['open', engagement_dir])
        else:
            subprocess.run(['xdg-open', engagement_dir])

        logger.info(f"✓ Opened engagement letter folder: {engagement_dir}")

        # =================================================================
        # FINAL SUMMARY
        # =================================================================
        logger.info("\n" + "=" * 70)
        logger.info("COMPLETE WORKFLOW FINISHED SUCCESSFULLY")
        logger.info("=" * 70)

        tax_files_count = len(cover_result['files']) + len(form_paths)
        engagement_files_count = len(engagement_result['generated_files'])
        total_files = tax_files_count + engagement_files_count

        logger.info(f"✓ Tax Package Files: {tax_files_count}")
        logger.info(f"✓ Engagement Letters: {engagement_files_count}")
        logger.info(f"✓ Total Files Generated: {total_files}")
        logger.info("=" * 70)

        return {
            'workflow_type': 'complete',
            'client_name': client_name,
            'draft_type': draft_type,
            'result': result,
            'summary': {
                'tax_package_files': tax_files_count,
                'engagement_letters': engagement_files_count,
                'total_files': total_files
            },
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
            'draft_type': client_data.get('draft_type'),
            'result': {'error': str(e)},
            'timestamp': datetime.now().isoformat(),
            'success': False
        }