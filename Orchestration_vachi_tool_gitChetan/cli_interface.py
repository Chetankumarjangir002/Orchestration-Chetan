"""
Simple CLI Interface for Tax Processing Orchestration
Makes it easy to run workflows without writing code
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import argparse
import json
import logging
from typing import Dict, Any, List

from tax_orchestration_main import TaxProcessingOrchestrator

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def show_output_location(result: Dict[str, Any]):
    """Display where files were saved"""
    print("\n" + "=" * 70)
    print("📁 OUTPUT LOCATION")
    print("=" * 70)

    if 'output_directory' in result.get('result', {}):
        output_dir = result['result']['output_directory']
        print(f"\n✅ All files saved to:")
        print(f"   {output_dir}")
        print(f"\n💡 Opening folder...")
        os.startfile(output_dir)
    else:
        print(f"\n✅ Files saved to: D:\\Vanshita sharma\\Output")
        print(f"\n💡 Opening folder...")
        os.startfile(r"D:\Vanshita sharma\Output")


def validate_file_path(path_str: str, file_type: str = "file") -> str:
    """Validate and return absolute file path"""
    if not path_str:
        return None

    # Strip quotes if user included them
    path_str = path_str.strip().strip('"').strip("'")

    path = Path(path_str).resolve()
    if not path.exists():
        raise FileNotFoundError(f"{file_type} not found: {path}")
    return str(path)


def run_tax_package_workflow():
    """Interactive tax package workflow"""
    print("\n" + "=" * 70)
    print("TAX PACKAGE GENERATION WORKFLOW")
    print("=" * 70)

    # Gather inputs
    client_name = input("\nClient Name: ").strip()
    if not client_name:
        print("❌ Client name is required")
        return

    excel_path = input("Cover Letter Excel Path: ").strip()
    try:
        excel_path = validate_file_path(excel_path, "Excel file")
    except FileNotFoundError as e:
        print(f"❌ {e}")
        return

    print("\nDraft Type:")
    print("  1. Preliminary Draft")
    print("  2. Revised Draft")
    print("  3. Final Package")
    draft_choice = input("Choose (1-3): ").strip()

    draft_types = {
        '1': 'Preliminary Draft',
        '2': 'Revised Draft',
        '3': 'Final Package'
    }
    draft_type = draft_types.get(draft_choice)
    if not draft_type:
        print("❌ Invalid choice")
        return

    tax_year = input("\nTax Year (e.g., 2024): ").strip() or "2024"

    completion_date = input("Completion Date (YYYY-MM-DD, default=today): ").strip()
    if not completion_date:
        completion_date = datetime.now().strftime('%Y-%m-%d')

    # Tax forms
    print("\nTax Form Paths (press Enter to skip):")
    form_990 = input("  Form 990 PDF: ").strip()
    form_199 = input("  Form 199 PDF: ").strip()
    form_rrf1 = input("  Form RRF-1 PDF: ").strip()

    form_paths = {}
    if form_990:
        try:
            form_paths['form_990'] = validate_file_path(form_990, "Form 990")
        except FileNotFoundError as e:
            print(f"⚠️ {e}")
    if form_199:
        try:
            form_paths['form_199'] = validate_file_path(form_199, "Form 199")
        except FileNotFoundError as e:
            print(f"⚠️ {e}")
    if form_rrf1:
        try:
            form_paths['form_rrf1'] = validate_file_path(form_rrf1, "Form RRF-1")
        except FileNotFoundError as e:
            print(f"⚠️ {e}")

    # Signature for final package
    signature_path = None
    if draft_type == 'Final Package':
        sig_path = input("\nSignature Image Path (press Enter to use default): ").strip()
        if sig_path:
            try:
                signature_path = validate_file_path(sig_path, "Signature")
            except FileNotFoundError as e:
                print(f"⚠️ {e}")

    # Prepare client data
    client_data = {
        'client_name': client_name,
        'excel_path': excel_path,
        'draft_type': draft_type,
        'tax_year': tax_year,
        'completion_date': completion_date,
        'form_paths': form_paths
    }

    if signature_path:
        client_data['signature_path'] = signature_path

    # Confirm
    print("\n" + "=" * 70)
    print("CONFIGURATION SUMMARY")
    print("=" * 70)
    print(f"Client: {client_name}")
    print(f"Draft Type: {draft_type}")
    print(f"Tax Year: {tax_year}")
    print(f"Date: {completion_date}")
    print(f"Forms: {len(form_paths)} provided")
    print("=" * 70)

    confirm = input("\nProceed? (yes/no): ").strip().lower()
    if confirm not in ['yes', 'y']:
        print("Cancelled")
        return

    # Run workflow
    try:
        print("\n🚀 Starting workflow...")
        orchestrator = TaxProcessingOrchestrator()
        result = orchestrator.run_complete_workflow('tax_package', client_data)

        print("\n" + "=" * 70)
        print("✅ WORKFLOW COMPLETE")
        print("=" * 70)

        if result.get('success'):
            print(f"\n✅ Tax package generated successfully!")
            print(f"Client: {result.get('client_name')}")
            print(f"Draft: {result.get('draft_type')}")
        else:
            error = result.get('result', {}).get('error', 'Unknown error')
            print(f"\n❌ Error: {error}")

    except Exception as e:
        logger.error(f"Workflow failed: {e}", exc_info=True)
        print(f"\n❌ Workflow failed: {e}")


def run_engagement_letters_workflow():
    """Interactive engagement letters workflow"""
    print("\n" + "=" * 70)
    print("ENGAGEMENT LETTERS GENERATION WORKFLOW")
    print("=" * 70)

    # Excel file
    excel_path = input("\nClient Data Excel Path: ").strip()
    try:
        excel_path = validate_file_path(excel_path, "Excel file")
    except FileNotFoundError as e:
        print(f"❌ {e}")
        return

    # Client type
    print("\nClient Type:")
    print("  1. Exempt Organization (Nonprofit)")
    print("  2. Individual")
    print("  3. Business")
    type_choice = input("Choose (1-3): ").strip()

    client_types = {
        '1': 'exempt_organization',
        '2': 'individual',
        '3': 'business'
    }
    client_type = client_types.get(type_choice)
    if not client_type:
        print("❌ Invalid choice")
        return

    # Firm type
    print("\nFirm:")
    print("  1. Harshwal")
    print("  2. Bluearrow")
    firm_choice = input("Choose (1-2): ").strip()

    firm_types = {
        '1': 'harshwal',
        '2': 'bluearrow'
    }
    firm_type = firm_types.get(firm_choice)
    if not firm_type:
        print("❌ Invalid choice")
        return

    # Output format
    print("\nOutput Format:")
    print("  1. Word (DOCX)")
    print("  2. PDF")
    format_choice = input("Choose (1-2): ").strip()

    output_formats = {
        '1': 'word',
        '2': 'pdf'
    }
    output_format = output_formats.get(format_choice, 'word')

    # Prepare data
    client_data = {
        'excel_path': excel_path,
        'client_type': client_type,
        'firm_type': firm_type,
        'output_format': output_format
    }

    # Confirm
    print("\n" + "=" * 70)
    print("CONFIGURATION SUMMARY")
    print("=" * 70)
    print(f"Excel: {Path(excel_path).name}")
    print(f"Client Type: {client_types[type_choice].replace('_', ' ').title()}")
    print(f"Firm: {firm_types[firm_choice].title()}")
    print(f"Format: {output_format.upper()}")
    print("=" * 70)

    confirm = input("\nProceed? (yes/no): ").strip().lower()
    if confirm not in ['yes', 'y']:
        print("Cancelled")
        return

    # Run workflow
    try:
        print("\n🚀 Starting workflow...")
        orchestrator = TaxProcessingOrchestrator()
        result = orchestrator.run_complete_workflow('engagement_letters', client_data)

        print("\n" + "=" * 70)
        print("✅ WORKFLOW COMPLETE")
        print("=" * 70)

        if result.get('success'):
            print(f"\n✅ Engagement letters generated successfully!")
            res = result.get('result', {})
            print(f"Generated: {len(res.get('generated_files', []))} letters")
        else:
            error = result.get('result', {}).get('error', 'Unknown error')
            print(f"\n❌ Error: {error}")

        show_output_location(result)

    except Exception as e:
        logger.error(f"Workflow failed: {e}", exc_info=True)
        print(f"\n❌ Workflow failed: {e}")


def run_complete_workflow():
    """Interactive complete workflow - UPDATED to support separate Excel files"""
    print("\n" + "=" * 70)
    print("COMPLETE WORKFLOW (Tax Package + Engagement Letter)")
    print("=" * 70)
    print("\nThis will generate BOTH tax package AND engagement letter")
    print("Note: Requires TWO different Excel files (one for each component)")

    # Client info
    print("\n" + "=" * 70)
    print("PART 1: CLIENT INFORMATION")
    print("=" * 70)
    client_name = input("\nClient Name: ").strip()
    if not client_name:
        print("❌ Client name is required")
        return

    # Tax Package Data
    print("\n" + "=" * 70)
    print("PART 2: TAX PACKAGE DATA")
    print("=" * 70)

    tax_excel = input("\nTax Package Excel (cover letter data): ").strip()
    try:
        tax_excel = validate_file_path(tax_excel, "Tax Package Excel")
    except FileNotFoundError as e:
        print(f"❌ {e}")
        return

    # Draft type
    print("\nDraft Type:")
    print("  1. Preliminary Draft")
    print("  2. Revised Draft")
    print("  3. Final Package")
    draft_choice = input("Choose (1-3): ").strip()

    draft_types = {
        '1': 'Preliminary Draft',
        '2': 'Revised Draft',
        '3': 'Final Package'
    }
    draft_type = draft_types.get(draft_choice)
    if not draft_type:
        print("❌ Invalid choice")
        return

    tax_year = input("\nTax Year (e.g., 2024): ").strip() or "2024"

    completion_date = input("Completion Date (YYYY-MM-DD, default=today): ").strip()
    if not completion_date:
        completion_date = datetime.now().strftime('%Y-%m-%d')

    # Tax forms (optional)
    print("\nTax Form Paths (press Enter to skip):")
    form_990 = input("  Form 990 PDF: ").strip()
    form_199 = input("  Form 199 PDF: ").strip()
    form_rrf1 = input("  Form RRF-1 PDF: ").strip()

    form_paths = {}
    if form_990:
        try:
            form_paths['form_990'] = validate_file_path(form_990, "Form 990")
        except FileNotFoundError as e:
            print(f"⚠️ {e}")
    if form_199:
        try:
            form_paths['form_199'] = validate_file_path(form_199, "Form 199")
        except FileNotFoundError as e:
            print(f"⚠️ {e}")
    if form_rrf1:
        try:
            form_paths['form_rrf1'] = validate_file_path(form_rrf1, "Form RRF-1")
        except FileNotFoundError as e:
            print(f"⚠️ {e}")

    # Signature for final package
    signature_path = None
    if draft_type == 'Final Package':
        sig_path = input("\nSignature Image Path (press Enter to use default): ").strip()
        if sig_path:
            try:
                signature_path = validate_file_path(sig_path, "Signature")
            except FileNotFoundError as e:
                print(f"⚠️ {e}")

    # Engagement Letter Data
    print("\n" + "=" * 70)
    print("PART 3: ENGAGEMENT LETTER DATA")
    print("=" * 70)

    engagement_excel = input("\nEngagement Letter Excel (client data): ").strip()
    try:
        engagement_excel = validate_file_path(engagement_excel, "Engagement Letter Excel")
    except FileNotFoundError as e:
        print(f"❌ {e}")
        return

    # Client type
    print("\nClient Type:")
    print("  1. Exempt Organization (Nonprofit)")
    print("  2. Individual")
    print("  3. Business")
    type_choice = input("Choose (1-3): ").strip()

    client_types = {
        '1': 'exempt_organization',
        '2': 'individual',
        '3': 'business'
    }
    client_type = client_types.get(type_choice)
    if not client_type:
        print("❌ Invalid choice")
        return

    # Firm type
    print("\nFirm:")
    print("  1. Harshwal")
    print("  2. Bluearrow")
    firm_choice = input("Choose (1-2): ").strip()

    firm_types = {
        '1': 'harshwal',
        '2': 'bluearrow'
    }
    firm_type = firm_types.get(firm_choice)
    if not firm_type:
        print("❌ Invalid choice")
        return

    # Output format
    print("\nOutput Format:")
    print("  1. Word (DOCX)")
    print("  2. PDF")
    format_choice = input("Choose (1-2): ").strip()

    output_formats = {
        '1': 'word',
        '2': 'pdf'
    }
    output_format = output_formats.get(format_choice, 'word')

    # Prepare client data with SEPARATE Excel paths
    client_data = {
        'client_name': client_name,
        'tax_excel_path': tax_excel,              # Separate Excel for tax package
        'engagement_excel_path': engagement_excel,  # Separate Excel for engagement letters
        'draft_type': draft_type,
        'tax_year': tax_year,
        'completion_date': completion_date,
        'form_paths': form_paths,
        'client_type': client_type,
        'firm_type': firm_type,
        'output_format': output_format
    }

    if signature_path:
        client_data['signature_path'] = signature_path

    # Confirm
    print("\n" + "=" * 70)
    print("CONFIGURATION SUMMARY")
    print("=" * 70)
    print(f"Client: {client_name}")
    print(f"\nTax Package:")
    print(f"  Excel: {Path(tax_excel).name}")
    print(f"  Draft: {draft_type}")
    print(f"  Tax Year: {tax_year}")
    print(f"  Date: {completion_date}")
    print(f"  Forms: {len(form_paths)} provided")
    print(f"\nEngagement Letter:")
    print(f"  Excel: {Path(engagement_excel).name}")
    print(f"  Client Type: {client_type.replace('_', ' ').title()}")
    print(f"  Firm: {firm_type.title()}")
    print(f"  Format: {output_format.upper()}")
    print("=" * 70)

    confirm = input("\nProceed? (yes/no): ").strip().lower()
    if confirm not in ['yes', 'y']:
        print("Cancelled")
        return

    # Run workflow
    try:
        print("\n🚀 Starting complete workflow...")
        orchestrator = TaxProcessingOrchestrator()
        result = orchestrator.run_complete_workflow('complete', client_data)

        print("\n" + "=" * 70)
        print("✅ WORKFLOW COMPLETE")
        print("=" * 70)

        if result.get('success'):
            summary = result.get('summary', {})
            print(f"\n✅ Complete workflow executed successfully!")
            print(f"\nFiles Generated:")
            print(f"  • Tax Package Files: {summary.get('tax_package_files', 0)}")
            print(f"  • Engagement Letters: {summary.get('engagement_letters', 0)}")
            print(f"  • Total: {summary.get('total_files', 0)}")
            print("\n✓ Output folders opened automatically")
        else:
            error = result.get('result', {}).get('error', 'Unknown error')
            print(f"\n❌ Error: {error}")

    except Exception as e:
        logger.error(f"Workflow failed: {e}", exc_info=True)
        print(f"\n❌ Workflow failed: {e}")


def main():
    """Main CLI entry point"""
    print("\n" + "=" * 70)
    print("TAX PROCESSING ORCHESTRATION - AI-POWERED WORKFLOW")
    print("=" * 70)

    print("\nAvailable Workflows:")
    print("  1. Tax Package Generation (Forms + Cover Letter)")
    print("  2. Engagement Letters Generation")
    print("  3. Complete Workflow (Both)")
    print("  4. Exit")

    choice = input("\nChoose workflow (1-4): ").strip()

    if choice == '1':
        run_tax_package_workflow()
    elif choice == '2':
        run_engagement_letters_workflow()
    elif choice == '3':
        run_complete_workflow()
    elif choice == '4':
        print("Goodbye!")
        return
    else:
        print("❌ Invalid choice")
        return

    # Ask if user wants to run another
    print("\n" + "=" * 70)
    another = input("Run another workflow? (yes/no): ").strip().lower()
    if another in ['yes', 'y']:
        main()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Goodbye!")
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print(f"\n❌ Unexpected error: {e}")