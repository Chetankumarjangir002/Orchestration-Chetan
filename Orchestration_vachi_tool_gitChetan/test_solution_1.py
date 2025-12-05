"""
Test Script for Solution 1: Direct Tool Calls
Run this to verify the complete workflow works correctly
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tax_orchestration_main import TaxProcessingOrchestrator


def test_complete_workflow_direct():
    """Test the complete workflow with direct tool calls"""

    print("=" * 70)
    print("TESTING COMPLETE WORKFLOW - SOLUTION 1 (DIRECT TOOLS)")
    print("=" * 70)

    # Initialize orchestrator
    try:
        orchestrator = TaxProcessingOrchestrator()
        print("✓ Orchestrator initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize orchestrator: {e}")
        return False

    # Prepare test data
    # ⚠️ UPDATE THESE PATHS WITH YOUR ACTUAL TEST FILES
    client_data = {
        # Tax Package Data
        'client_name': 'Test Nonprofit Organization, Inc.',
        'excel_path': r'C:\Users\vanshita.sharma\Downloads\Cover Letter Input file (2).xlsx',  # UPDATE THIS
        'draft_type': 'Preliminary Draft',
        'tax_year': '2024',
        'completion_date': '2025-01-27',
        'form_paths': {
            # Optional - comment out if you don't have forms ready
            # 'form_990': r'C:\path\to\form_990.pdf',
            # 'form_199': r'C:\path\to\form_199.pdf',
            # 'form_rrf1': r'C:\path\to\form_rrf1.pdf'
        },
        # 'signature_path': r'C:\path\to\signature.png',  # For final package

        # Engagement Letter Data
        'client_type': 'exempt_organization',
        'firm_type': 'harshwal',
        'output_format': 'word'
    }

    print("\n" + "=" * 70)
    print("TEST CONFIGURATION")
    print("=" * 70)
    print(f"Client: {client_data['client_name']}")
    print(f"Excel: {client_data['excel_path']}")
    print(f"Draft: {client_data['draft_type']}")
    print(f"Client Type: {client_data['client_type']}")
    print(f"Firm: {client_data['firm_type']}")
    print("=" * 70)

    # Validate Excel file exists
    if not os.path.exists(client_data['excel_path']):
        print(f"\n⚠️ Excel file not found: {client_data['excel_path']}")
        print("Please update the excel_path in this test script with your actual file path")
        return False

    print("\n✓ Excel file found")

    # Confirm before running
    response = input("\nProceed with test? (yes/no): ").strip().lower()
    if response not in ['yes', 'y']:
        print("Test cancelled")
        return False

    # Run the workflow
    print("\n" + "=" * 70)
    print("EXECUTING WORKFLOW...")
    print("=" * 70)

    try:
        result = orchestrator.run_complete_workflow('complete', client_data)

        print("\n" + "=" * 70)
        print("TEST RESULTS")
        print("=" * 70)

        if result.get('success'):
            print("✅ WORKFLOW SUCCEEDED")
            print(f"\nClient: {result['client_name']}")
            print(f"Workflow Type: {result['workflow_type']}")
            print(f"Timestamp: {result['timestamp']}")

            if 'summary' in result:
                summary = result['summary']
                print(f"\nFiles Generated:")
                print(f"  - Tax Package Files: {summary['tax_package_files']}")
                print(f"  - Engagement Letters: {summary['engagement_letters']}")
                print(f"  - Total: {summary['total_files']}")

            print("\n✓ Output folders should have opened automatically")
            print("✓ Check D:\\Vanshita sharma\\Output for generated files")

            return True
        else:
            print("❌ WORKFLOW FAILED")
            print(f"\nError: {result.get('result', {}).get('error', 'Unknown error')}")
            return False

    except Exception as e:
        print("\n❌ WORKFLOW FAILED WITH EXCEPTION")
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_individual_workflows():
    """Test tax package and engagement letters separately"""

    print("=" * 70)
    print("TESTING INDIVIDUAL WORKFLOWS")
    print("=" * 70)

    orchestrator = TaxProcessingOrchestrator()

    # Test 1: Tax Package Only
    print("\n--- TEST 1: TAX PACKAGE ONLY ---")
    tax_data = {
        'client_name': 'Test Nonprofit Org',
        'excel_path': r'C:\path\to\cover_letter_data.xlsx',  # UPDATE THIS
        'draft_type': 'Preliminary Draft',
        'tax_year': '2024',
        'completion_date': '2025-01-27',
        'form_paths': {}
    }

    if os.path.exists(tax_data['excel_path']):
        try:
            result = orchestrator.run_complete_workflow('tax_package', tax_data)
            if result.get('success'):
                print("✅ Tax package workflow succeeded")
            else:
                print("❌ Tax package workflow failed")
        except Exception as e:
            print(f"❌ Tax package workflow error: {e}")
    else:
        print(f"⚠️ Skipped - Excel not found: {tax_data['excel_path']}")

    # Test 2: Engagement Letters Only
    print("\n--- TEST 2: ENGAGEMENT LETTERS ONLY ---")
    engagement_data = {
        'excel_path': r'C:\path\to\clients.xlsx',  # UPDATE THIS
        'client_type': 'exempt_organization',
        'firm_type': 'harshwal',
        'output_format': 'word'
    }

    if os.path.exists(engagement_data['excel_path']):
        try:
            result = orchestrator.run_complete_workflow('engagement_letters', engagement_data)
            if result.get('success'):
                print("✅ Engagement letters workflow succeeded")
            else:
                print("❌ Engagement letters workflow failed")
        except Exception as e:
            print(f"❌ Engagement letters workflow error: {e}")
    else:
        print(f"⚠️ Skipped - Excel not found: {engagement_data['excel_path']}")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("TAX PROCESSING ORCHESTRATION - TEST SUITE")
    print("=" * 70)
    print("\nTest Options:")
    print("1. Test Complete Workflow (recommended)")
    print("2. Test Individual Workflows")
    print("3. Exit")

    choice = input("\nChoose test (1-3): ").strip()

    if choice == '1':
        success = test_complete_workflow_direct()
        if success:
            print("\n✅ All tests passed!")
        else:
            print("\n❌ Tests failed - check error messages above")
    elif choice == '2':
        test_individual_workflows()
    elif choice == '3':
        print("Exiting...")
    else:
        print("Invalid choice")

    print("\n" + "=" * 70)
    print("TEST COMPLETE")
    print("=" * 70)