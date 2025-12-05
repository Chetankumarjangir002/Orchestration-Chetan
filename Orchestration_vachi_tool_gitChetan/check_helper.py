"""
Check helper_functions.py content
"""
from pathlib import Path
import re

helper_path = Path("utils/helper_functions.py")

if helper_path.exists():
    with open(helper_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Find all function definitions
    functions = re.findall(r'^def (\w+)', content, re.MULTILINE)

    print("=" * 70)
    print("FUNCTIONS IN helper_functions.py:")
    print("=" * 70)
    for func in functions:
        print(f"  ✓ {func}")

    print(f"\nTotal functions: {len(functions)}")

    # Check specifically for format_client_name
    if 'format_client_name' in functions:
        print("\n✅ format_client_name EXISTS")
    else:
        print("\n❌ format_client_name MISSING")
else:
    print("❌ File not found!")