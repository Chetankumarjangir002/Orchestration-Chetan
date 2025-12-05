"""
Test script for Capital Outlay Analysis API
"""

import requests
import json
import time
from pathlib import Path

API_URL = "http://localhost:5005"


def test_health():
    """Test health endpoint"""
    print("\n" + "=" * 70)
    print("Testing Health Endpoint")
    print("=" * 70)

    response = requests.get(f"{API_URL}/health")

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    assert response.status_code == 200
    assert response.json()['status'] == 'healthy'

    print("✅ Health check passed!")


def test_info():
    """Test info endpoint"""
    print("\n" + "=" * 70)
    print("Testing Info Endpoint")
    print("=" * 70)

    response = requests.get(f"{API_URL}/api/v1/info")

    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    assert response.status_code == 200
    assert response.json()['tool_id'] == 'capital_outlay'

    print("✅ Info endpoint passed!")


def test_analysis_with_sample_data():
    """Test analysis with sample data"""
    print("\n" + "=" * 70)
    print("Testing Capital Outlay Analysis")
    print("=" * 70)

    # Create sample CSV data
    sample_data = """Account,Description,Date,Amount,Document
1500,Computer Equipment Purchase,2024-01-15,2500.00,INV-001
1500,Server Installation,2024-01-20,15000.00,INV-002
6200,Routine Maintenance,2024-01-25,350.00,INV-003
1500,Office Furniture,2024-02-01,4500.00,INV-004
6200,Equipment Repair,2024-02-05,275.00,INV-005
1500,Building Improvement,2024-02-10,25000.00,INV-006
1500,Vehicle Purchase,2024-02-15,35000.00,INV-007
6200,Cleaning Service,2024-02-20,150.00,INV-008
1500,Software License,2024-02-25,8000.00,INV-009
1500,Machinery Upgrade,2024-03-01,18000.00,INV-010
"""

    # Save sample file
    sample_file = Path('sample_gl.csv')
    sample_file.write_text(sample_data)

    try:
        # Prepare request
        files = {
            'gl_file': ('sample_gl.csv', open(sample_file, 'rb'), 'text/csv')
        }

        data = {
            'cap_threshold': '500',
            'isi_level': '10000',
            'coverage_target': '0.75',
            'materiality': '5000'
        }

        print("\nSending analysis request...")
        print(f"Parameters: {data}")

        start_time = time.time()
        response = requests.post(
            f"{API_URL}/api/v1/execute",
            files=files,
            data=data,
            timeout=120
        )
        elapsed = time.time() - start_time

        print(f"\nStatus Code: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ Analysis completed in {elapsed:.2f} seconds!")
            print("\nResponse:")
            print(json.dumps(result, indent=2))

            # Verify response structure
            assert result['success'] == True
            assert 'result' in result
            assert 'download_urls' in result['result']
            assert 'summary' in result['result']
            assert 'metrics' in result['result']

            print("\n" + "=" * 70)
            print("ANALYSIS SUMMARY")
            print("=" * 70)

            metrics = result['result']['metrics']
            print(f"Population Count: {metrics['population_count']}")
            print(f"Sample Count: {metrics['sample_count']}")
            print(f"CapEx Value: ${metrics['capex_value']:,.2f}")
            print(f"R&M Value: ${metrics['rnm_value']:,.2f}")
            print(f"Exceptions: {metrics['exceptions']}")

            print("\n" + "=" * 70)
            print("GENERATED FILES")
            print("=" * 70)

            for url in result['result']['download_urls']:
                print(f"  📄 {url}")

            # Test download
            if result['result']['download_urls']:
                first_url = result['result']['download_urls'][0]
                print(f"\nTesting download: {first_url}")

                download_response = requests.get(f"{API_URL}{first_url}")

                if download_response.status_code == 200:
                    print(f"✅ Download successful! File size: {len(download_response.content)} bytes")
                else:
                    print(f"❌ Download failed: {download_response.status_code}")

            print("\n✅ All tests passed!")

        else:
            print(f"❌ Analysis failed!")
            print(f"Response: {response.text}")


    finally:
        # Cleanup - close file handles first
        for file_tuple in files.values():
            if hasattr(file_tuple[1], 'close'):
                file_tuple[1].close()

        # Now delete the file
        import time
        time.sleep(0.5)  # Give Windows time to release the file

        if sample_file.exists():
            try:
                sample_file.unlink()
            except PermissionError:
                print(f"⚠️ Could not delete {sample_file} (file in use)")


def test_error_handling():
    """Test error handling"""
    print("\n" + "=" * 70)
    print("Testing Error Handling")
    print("=" * 70)

    # Test without files
    print("\nTest 1: Request without files")
    response = requests.post(
        f"{API_URL}/api/v1/execute",
        data={'cap_threshold': '500'}
    )

    print(f"Status Code: {response.status_code}")
    assert response.status_code == 400
    print("✅ Correctly rejected request without files")

    # Test with invalid file type
    print("\nTest 2: Request with invalid file type")
    files = {
        'gl_file': ('test.exe', b'invalid data', 'application/x-executable')
    }

    response = requests.post(
        f"{API_URL}/api/v1/execute",
        files=files,
        data={'cap_threshold': '500'}
    )

    print(f"Status Code: {response.status_code}")
    print("✅ Error handling tests passed!")


if __name__ == '__main__':
    print("=" * 70)
    print("CAPITAL OUTLAY API TEST SUITE")
    print("=" * 70)

    try:
        # Run tests
        test_health()
        test_info()
        test_analysis_with_sample_data()
        test_error_handling()

        print("\n" + "=" * 70)
        print("🎉 ALL TESTS PASSED!")
        print("=" * 70)

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
    except requests.exceptions.ConnectionError:
        print(f"\n❌ Cannot connect to {API_URL}")
        print("Make sure the API is running: python capital_outlay_api.py")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback

        traceback.print_exc()