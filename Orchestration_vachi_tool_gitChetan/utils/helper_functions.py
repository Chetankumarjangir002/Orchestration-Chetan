# utils/helper_functions.py - FIXED core helper functions
import re
import logging
from datetime import datetime
from docx import Document
from docx.shared import Pt

logger = logging.getLogger(__name__)


def generate_client_short_name(client_name):
    """FIXED: Generate client short name from full client name - not just first letter"""
    if not client_name:
        return "CLIENT"

    # Remove common business suffixes and convert to uppercase - FROM WORKING app2.py
    business_suffixes = [
        'Pvt Ltd', 'Private Limited', 'Ltd', 'Limited',
        'Inc.', 'Inc', 'Corporation', 'Corp.', 'Corp',
        'LLC', 'LLP', 'Co.', 'Company', 'L.P.', 'LP'
    ]

    # Clean the client name
    clean_name = client_name.strip()
    # Remove commas first
    clean_name = clean_name.replace(',', '')

    # Remove business suffixes (case insensitive)
    for suffix in business_suffixes:
        # Create pattern that matches the suffix at word boundaries
        pattern = rf'\b{re.escape(suffix)}\b'
        clean_name = re.sub(pattern, '', clean_name, flags=re.IGNORECASE).strip()

    # Split into words and get first letter of each word - FIXED to get all letters
    words = clean_name.split()
    short_name = ''.join([word[0].upper() for word in words if word and len(word) > 0])

    # If we get less than 2 characters, use first 3-4 characters of the first word
    if len(short_name) < 2 and words:
        short_name = words[0][:4].upper()

    # Ensure we have at least something
    if not short_name:
        short_name = "CLIENT"

    logger.info(f"Generated client short name: '{client_name}' -> '{short_name}'")
    return short_name


def extract_data_from_n8n_response(n8n_response):
    """FIXED: Extract data from n8n response with COMPLETE ADDRESS handling"""
    try:
        # Handle different response formats
        if isinstance(n8n_response, list) and len(n8n_response) > 0:
            data = n8n_response[0]
        elif isinstance(n8n_response, dict):
            data = n8n_response
        else:
            logger.warning("Unexpected n8n response format for data extraction")
            data = {}

        # Extract basic data
        extracted_data = {
            'printed_name': data.get('Signing Person', '').strip(),
            'title': data.get('Title', '').strip(),
            'org_name': data.get('Client name', '').strip(),
            'fiscal_year': data.get('Fiscal Year', '').strip(),
            'total_revenue': data.get('Total Revenue', '0')
        }

        # FIXED: Build COMPLETE address (Address Line 1, 2, City, State, ZIP) - FROM RRFGenerator.py
        address_parts = []

        # Address Line 1
        addr1 = data.get('Address Line 1', '').strip()
        if addr1:
            address_parts.append(addr1)

        # Address Line 2 (if exists)
        addr2 = data.get('Address Line 2', '').strip()
        if addr2:
            address_parts.append(addr2)

        # FIXED: Add City, State, ZIP on separate line
        city = data.get('City', '').strip()
        state = data.get('State', '').strip()
        zip_code = data.get('ZIP Code', '').strip() or data.get('ZIP', '').strip()

        # Build city/state/zip line
        city_state_zip_parts = []
        if city:
            city_state_zip_parts.append(city)
        if state:
            if city:
                city_state_zip_parts.append(f", {state}")
            else:
                city_state_zip_parts.append(state)
        if zip_code:
            city_state_zip_parts.append(f" {zip_code}")

        if city_state_zip_parts:
            address_parts.append(''.join(city_state_zip_parts))

        # Join all address parts with newlines
        extracted_data['address'] = '\n'.join(address_parts) if address_parts else ''

        logger.info(f"Extracted COMPLETE address: {extracted_data['address']}")
        logger.info(f"Extracted data: {extracted_data}")

        return extracted_data

    except Exception as e:
        logger.error(f"Error extracting data from n8n response: {e}")
        # Return fallback data structure
        return {
            'printed_name': '',
            'title': '',
            'org_name': '',
            'address': '',
            'fiscal_year': '',
            'total_revenue': '0'
        }


def calculate_fee_based_on_revenue(total_revenue):
    """Calculate fee based on revenue tiers - FROM WORKING RRFGenerator.py"""
    try:
        revenue = float(total_revenue)
    except (ValueError, TypeError):
        logger.warning(f"Invalid revenue value: {total_revenue}, using minimum fee")
        return 25

    if revenue < 50000:
        return 25
    elif 50000 <= revenue < 100000:
        return 50
    elif 100001 <= revenue < 250000:
        return 75
    elif 250001 <= revenue < 1000000:
        return 100
    elif 1000001 <= revenue < 5000000:
        return 200
    elif 5000001 <= revenue < 20000000:
        return 400
    elif 20000001 <= revenue < 100000000:
        return 800
    elif 100000001 <= revenue < 500000000:
        return 1000
    else:
        return 1200


def format_approval_date(date_str):
    """Format approval date - FROM WORKING RRFGenerator.py"""
    try:
        formatted_date = datetime.strptime(date_str, '%Y-%m-%d').strftime('%B %d, %Y')
        return formatted_date
    except ValueError:
        return date_str if date_str else ""


def apply_times_new_roman_font(doc, approval_date):
    """FIXED: Apply Times New Roman font to all document elements (was apply_book_antiqua_font)"""
    # Process all paragraphs
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            run.font.name = 'Times New Roman'  # FIXED: Changed from Book Antiqua
            run.font.size = Pt(12)  # Set consistent size

        # Bold formatting for specific content
        if paragraph.text.startswith("Note:"):
            for run in paragraph.runs:
                run.font.bold = True

        # Handle special date formatting
        if paragraph.text.startswith("Forms 990 and 199 have been filed"):
            match = re.search(r'([A-Za-z]+ \d{1,2}, \d{4})', paragraph.text)
            if match:
                date_value = match.group(0)
                if date_value:
                    before_date = paragraph.text.split(date_value)[0]
                    after_date = paragraph.text.split(date_value)[1]
                    paragraph.clear()

                    run_before_date = paragraph.add_run(before_date)
                    run_before_date.font.name = 'Times New Roman'  # FIXED
                    run_before_date.font.size = Pt(12)

                    run_date = paragraph.add_run(date_value)
                    run_date.font.name = 'Times New Roman'  # FIXED
                    run_date.font.size = Pt(12)
                    run_date.font.bold = True

                    run_after_date = paragraph.add_run(after_date)
                    run_after_date.font.name = 'Times New Roman'  # FIXED
                    run_after_date.font.size = Pt(12)

    # Process all tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.name = 'Times New Roman'  # FIXED
                        run.font.size = Pt(12)

                    # Handle special date formatting in tables
                    if paragraph.text.startswith("Forms 990 and 199 have been filed"):
                        match = re.search(r'([A-Za-z]+ \d{1,2}, \d{4})', paragraph.text)
                        if match:
                            date_value = match.group(0)
                            if date_value:
                                before_date = paragraph.text.split(date_value)[0]
                                after_date = paragraph.text.split(date_value)[1]
                                paragraph.clear()

                                run_before_date = paragraph.add_run(before_date)
                                run_before_date.font.name = 'Times New Roman'  # FIXED
                                run_before_date.font.size = Pt(12)

                                run_date = paragraph.add_run(date_value)
                                run_date.font.name = 'Times New Roman'  # FIXED
                                run_date.font.size = Pt(12)
                                run_date.font.bold = True

                                run_after_date = paragraph.add_run(after_date)
                                run_after_date.font.name = 'Times New Roman'  # FIXED
                                run_after_date.font.size = Pt(12)


def fill_rrf_template(template_path, data, final_output_path):
    """FIXED: Fill RRF template with Times New Roman font - FROM WORKING RRFGenerator.py"""
    doc = Document(template_path)

    # Format the Date as "January 20, 2025"
    formatted_date = datetime.now().strftime('%B %d, %Y')
    approval_date = data.get("approval_date", "")  # Get the approval date

    # Mapping placeholders to actual values - FROM WORKING RRFGenerator.py
    placeholders = {
        '<<Date>>': formatted_date,
        '<<Signing Person>>': data.get('printed_name', ''),
        '<<Title>>': data.get('title', ''),
        '<<Client Name>>': data.get('org_name', ''),
        '<<Address>>': data.get('address', ''),  # Now includes complete address
        '<<First Name>>': data.get('printed_name', '').split()[0] if data.get('printed_name') else '',
        '<<Fee>>': f"${data.get('fee', 0):.2f}",
        '<<Fiscal Year>>': data.get('fiscal_year', ''),
        '<<Date1>>': approval_date,  # Approval Date
    }

    def replace_placeholder(run_list, placeholder, value):
        full_text = ''.join(run.text for run in run_list)
        if placeholder not in full_text:
            return False
        new_text = full_text.replace(placeholder, value)
        for run in run_list:
            run.text = ''
        if run_list:
            run_list[0].text = new_text
        return True

    def process_paragraphs(paragraphs):
        for para in paragraphs:
            runs = para.runs
            for placeholder, value in placeholders.items():
                if replace_placeholder(runs, placeholder, value):
                    logger.info(f"Replaced {placeholder} with {value}")

    # Process main document
    process_paragraphs(doc.paragraphs)

    # Process tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                process_paragraphs(cell.paragraphs)

    # FIXED: Apply Times New Roman font style after replacement
    apply_times_new_roman_font(doc, formatted_date)

    doc.save(final_output_path)
    logger.info(f"RRF document saved to {final_output_path} with Times New Roman fonts")


def format_client_name(client_name):
    """Format client name to proper title case with correct punctuation handling"""
    if not client_name:
        return client_name

    # Handle special cases and common business terms
    special_words = {
        'llc': 'LLC',
        'inc': 'Inc.',
        'corp': 'Corp.',
        'ltd': 'Ltd.',
        'co': 'Co.',
        'lp': 'LP',
        'llp': 'LLP',
        'pllc': 'PLLC',
        'usa': 'USA',
        'us': 'US',
        'uk': 'UK',
    }

    # Convert to title case first
    formatted_name = client_name.title()

    # Handle special words
    words = formatted_name.split()
    formatted_words = []

    for word in words:
        # Extract the actual word without punctuation
        clean_word = ''.join(c for c in word if c.isalnum()).lower()

        if clean_word in special_words:
            # Get original punctuation
            punctuation = ''.join(c for c in word if not c.isalnum())
            result_word = special_words[clean_word]

            # Add back punctuation (but avoid double periods)
            if punctuation and punctuation != '.':
                result_word = result_word + punctuation
            elif punctuation == '.' and not result_word.endswith('.'):
                result_word = result_word + punctuation

            formatted_words.append(result_word)
        else:
            formatted_words.append(word)

    result = ' '.join(formatted_words)

    # Remove any double periods
    result = result.replace('..', '.')

    return result

def send_to_n8n(pdf_b64, webhook_url, timeout=200):
    """Send PDF to n8n webhook with enhanced error handling"""
    import requests

    payload = {'pdf_base64': pdf_b64}
    try:
        logger.info(f"Sending PDF to n8n webhook: {webhook_url}")
        resp = requests.post(webhook_url, json=payload, timeout=timeout)
        resp.raise_for_status()

        if not resp.content:
            logger.error("n8n returned empty response")
            raise ValueError("Empty response from n8n webhook")

        return resp.json()
    except requests.RequestException as e:
        logger.error(f"n8n webhook error: {str(e)}")
        raise