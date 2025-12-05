"""
Debug script to test engagement letter generation directly
"""

import os
import sys
from pathlib import Path

# Add project to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from tools.tax_tools import EngagementLetterGeneratorTool
from utils.excel_processor import ExcelProcessor  # FIXED: Import from utils

def test_generation():
    """Test engagement letter generation with debugging"""

    print("=" * 70)
    print("ENGAGEMENT LETTER GENERATION TEST")
    print("=" * 70)

    # Your Excel file path
    excel_path = r"C:\Users\vanshita.sharma\Downloads\Input File For EL Generation - Other.xlsx"

    print(f"\n1. Checking Excel file...")
    if not os.path.exists(excel_path):
        print(f"❌ ERROR: Excel file not found at: {excel_path}")
        return
    print(f"✓ Excel file exists: {excel_path}")

    print(f"\n2. Creating tool instance...")
    try:
        tool = EngagementLetterGeneratorTool()
        print("✓ Tool created successfully")
    except Exception as e:
        print(f"❌ ERROR creating tool: {e}")
        import traceback
        traceback.print_exc()
        return

    print(f"\n3. Processing Excel file (preview)...")
    try:
        # Try to read the Excel file directly
        processor = ExcelProcessor()  # FIXED: Create processor from utils

        clients_data = processor.process_excel_file(excel_path, 'business')
        print(f"✓ Found {len(clients_data)} clients in Excel")

        print("\nClient Data Preview:")
        print("-" * 70)
        for i, client in enumerate(clients_data, 1):
            print(f"\nClient {i}:")
            print(f"  Name: {client.get('Client Name', 'N/A')}")
            print(f"  Address: {client.get('Address', 'N/A')}")
            print(f"  City: {client.get('City', 'N/A')}")
            print(f"  State: {client.get('State', 'N/A')}")
            print(f"  ZIP: {client.get('ZIP', 'N/A')}")
            print(f"  Fees: ${client.get('Fees', 0):,.2f}")
            if client.get('Phone'):
                print(f"  Phone: {client.get('Phone')}")
            if client.get('Email'):
                print(f"  Email: {client.get('Email')}")

        print("-" * 70)

    except Exception as e:
        print(f"❌ ERROR processing Excel: {e}")
        import traceback
        traceback.print_exc()
        return

    print(f"\n4. Generating engagement letters...")
    try:
        result = tool.generate_engagement_letters(
            excel_path=excel_path,
            client_type='business',
            firm_type='bluearrow',
            output_format='word'
        )

        print(f"\n" + "=" * 70)
        print("✅ SUCCESS!")
        print("=" * 70)
        print(f"\nOutput directory: {result['output_directory']}")
        print(f"Generated files: {len(result['generated_files'])}")
        print(f"Manifest: {result.get('manifest_path', 'N/A')}")

        if result['generated_files']:
            print("\nGenerated Files:")
            print("-" * 70)
            for file_info in result['generated_files']:
                print(f"\n  Client: {file_info['client_name']}")
                print(f"  Path: {file_info['path']}")
                print(f"  Format: {file_info['format'].upper()}")
                print(f"  Exists: {os.path.exists(file_info['path'])}")
                if os.path.exists(file_info['path']):
                    print(f"  Size: {file_info['size']:,} bytes ({file_info['size']/1024:.1f} KB)")

        if result.get('errors'):
            print("\n⚠️ Errors encountered:")
            for error in result['errors']:
                print(f"  - {error}")

        print("\n" + "-" * 70)
        print("\n📁 Opening output folder...")

        # Open the output folder
        os.startfile(result['output_directory'])

    except Exception as e:
        print(f"\n❌ ERROR generating letters: {e}")
        import traceback
        traceback.print_exc()
        return

    print("\n" + "=" * 70)
    print("TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    test_generation()