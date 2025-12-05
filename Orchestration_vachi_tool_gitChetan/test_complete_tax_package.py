"""
Test Complete Tax Package with PDF Forms
"""

import os
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from tools.tax_tools import TaxPackageGeneratorTool


def test_complete_tax_package():
    """Test tax package with PDF form processing"""
    print("\n" + "=" * 70)
    print("TESTING COMPLETE TAX PACKAGE (Cover Letter + Forms)")
    print("=" * 70)

    # UPDATE THESE PATHS
    excel_path = r"C:\Users\vanshita.sharma\Downloads\cover_letter_data.xlsx"
    client_name = "Sample Nonprofit Organization"

    # PDF Forms (update with actual paths when you have them)
    form_paths = {
        'form_990': r"C:\path\to\form_990.pdf",  # UPDATE THIS
        'form_199': r"C:\path\to\form_199.pdf",  # UPDATE THIS
        'form_rrf1': r"C:\path\to\form_rrf1.pdf"  # UPDATE THIS
    }

    # Signature for final package
    signature_path = r"C:\Users\vanshita.sharma\PycharmProjects\PythonProject\vachi_crewai\static\logos\SH Sign.png"

    if not os.path.exists(excel_path):
        print(f"\n❌ Excel file not found")
        return

    try:
        tool = TaxPackageGeneratorTool()

        # Step 1: Generate cover letter
        print("\n" + "=" * 70)
        print("STEP 1: GENERATING COVER LETTER")
        print("=" * 70)

        cover_result = tool.generate_cover_letter(
            excel_path=excel_path,
            client_name=client_name,
            draft_type='Final Package',
            tax_year='2024',
            output_format='both'
        )

        print(f"\n✅ Cover letter generated:")
        for fmt, path in cover_result['files'].items():
            print(f"  - {fmt.upper()}: {path}")

        # Step 2: Process tax forms (if available)
        available_forms = {k: v for k, v in form_paths.items() if os.path.exists(v)}

        if available_forms:
            print("\n" + "=" * 70)
            print("STEP 2: PROCESSING TAX FORMS")
            print("=" * 70)

            forms_result = tool.process_tax_forms(
                form_paths=available_forms,
                client_name=client_name,
                draft_type='Final Package',
                completion_date=datetime.now().strftime('%Y-%m-%d'),
                signature_path=signature_path if os.path.exists(signature_path) else None
            )

            print(f"\n✅ Tax forms processed:")
            for form_type, path in forms_result['processed_forms'].items():
                print(f"  - {form_type}: {path}")
        else:
            print("\n⚠️ No tax form PDFs found - skipping form processing")
            print("   Cover letter generated successfully!")

        # Final summary
        print("\n" + "=" * 70)
        print("✅ TAX PACKAGE COMPLETE")
        print("=" * 70)

        output_dir = str(Path(cover_result['files']['docx']).parent)

        print(f"\nOutput directory: {output_dir}")
        print("\nGenerated files:")
        print("  Cover Letters:")
        for fmt, path in cover_result['files'].items():
            print(f"    - {Path(path).name}")

        if available_forms:
            print("  Tax Forms:")
            for form_type, path in forms_result['processed_forms'].items():
                print(f"    - {Path(path).name}")

        # Open folder
        import subprocess
        import platform

        if platform.system() == 'Windows':
            os.startfile(output_dir)

        print(f"\n📁 Opened output folder")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_complete_tax_package()