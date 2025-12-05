"""
Test Complete Workflow with Separate Excel Files
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from tax_orchestration_main import TaxProcessingOrchestrator

orchestrator = TaxProcessingOrchestrator()

# UPDATE THESE TWO PATHS
tax_excel = r'C:\Users\vanshita.sharma\Downloads\Cover Letter Input file (2).xlsx'
engagement_excel = r"C:\Users\vanshita.sharma\Downloads\Input File For EL Generation (2).xlsx"  # CHANGE THIS!

client_data = {
    'client_name': 'Test Nonprofit Organization, Inc.',

    # Two separate Excel files
    'tax_excel_path': tax_excel,
    'engagement_excel_path': engagement_excel,

    # Tax package fields
    'draft_type': 'Preliminary Draft',
    'tax_year': '2024',
    'completion_date': '2025-01-28',
    'form_paths': {},

    # Engagement letter fields
    'client_type': 'exempt_organization',
    'firm_type': 'harshwal',
    'output_format': 'word'
}

print("Running complete workflow...")
result = orchestrator.run_complete_workflow('complete', client_data)

if result.get('success'):
    print("\n✅ SUCCESS!")
    summary = result.get('summary', {})
    print(f"Tax Package Files: {summary.get('tax_package_files', 0)}")
    print(f"Engagement Letters: {summary.get('engagement_letters', 0)}")
    print(f"Total: {summary.get('total_files', 0)}")
else:
    print("\n❌ FAILED")
    print(f"Error: {result.get('result', {}).get('error', 'Unknown')}")