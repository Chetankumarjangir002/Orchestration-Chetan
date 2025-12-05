# utils/excel_processor.py - FIXED VERSION with enhanced error handling
import pandas as pd
import logging
from datetime import datetime
import re

logger = logging.getLogger(__name__)


class ExcelProcessor:
    """Process Excel files for cover letter generation - FIXED VERSION"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def process_excel(self, file_path, client_name, draft_type, tax_year):
        """Process Excel file and extract cover letter data with FIXED error handling"""
        try:
            # Read Excel file with better error handling
            try:
                df = pd.read_excel(file_path, sheet_name=0)  # Read first sheet
            except Exception as excel_error:
                self.logger.error(f"Failed to read Excel file {file_path}: {excel_error}")
                # Try with different engines
                try:
                    df = pd.read_excel(file_path, sheet_name=0, engine='openpyxl')
                except:
                    try:
                        df = pd.read_excel(file_path, sheet_name=0, engine='xlrd')
                    except Exception as final_error:
                        raise Exception(f"Could not read Excel file with any available engine: {final_error}")

            # Clean column names
            df.columns = df.columns.str.strip()

            # Process the data based on expected structure
            cover_letter_data = self._extract_cover_letter_data(df, client_name, draft_type, tax_year)

            self.logger.info(f"Successfully processed Excel file: {file_path}")
            return cover_letter_data

        except Exception as e:
            self.logger.error(f"Error processing Excel file {file_path}: {str(e)}")
            raise

    def _extract_cover_letter_data(self, df, client_name, draft_type, tax_year):
        """Extract relevant data for cover letter generation - FIXED VERSION"""
        try:
            # Initialize cover letter data structure
            cover_letter_data = {
                'client_name': client_name,
                'draft_type': draft_type,
                'tax_year': tax_year,
                'current_date': datetime.now().strftime('%B %d, %Y'),
                'sections': []
            }

            # Process different sections based on Excel structure
            # This is a generic processor - adjust based on your Excel format

            # Look for common column patterns with more flexibility
            description_col = None
            possible_desc_cols = ['Description', 'Item', 'description', 'item', 'Details', 'details']

            for col in possible_desc_cols:
                if col in df.columns:
                    description_col = col
                    break

            if description_col:
                sections = {}
                current_section = 'General'

                for idx, row in df.iterrows():
                    # Skip empty rows
                    if pd.isna(row[description_col]) or str(row[description_col]).strip() == '':
                        continue

                    description = str(row[description_col]).strip()

                    # Skip very short descriptions (likely headers or noise)
                    if len(description) < 2:
                        continue

                    # Detect section headers (usually in ALL CAPS or specific patterns)
                    if self._is_section_header(description):
                        current_section = description.title()
                        if current_section not in sections:
                            sections[current_section] = []
                        continue

                    # Add item to current section
                    if current_section not in sections:
                        sections[current_section] = []

                    item_data = {
                        'description': description,
                        'details': self._extract_item_details(row)
                    }

                    sections[current_section].append(item_data)

                # Convert sections dict to list format
                for section_name, items in sections.items():
                    if items:  # Only add non-empty sections
                        cover_letter_data['sections'].append({
                            'title': section_name,
                            'items': items
                        })
            else:
                # Fallback: create a single section with all non-empty rows
                self.logger.warning("No standard description column found, using fallback processing")
                items = []
                for idx, row in df.iterrows():
                    # Try to find any text content in the row
                    row_text = []
                    for col in df.columns:
                        if pd.notna(row[col]) and str(row[col]).strip():
                            row_text.append(str(row[col]).strip())

                    if row_text:
                        item_data = {
                            'description': ' - '.join(row_text[:2]),  # Use first 2 non-empty columns
                            'details': self._extract_item_details(row)
                        }
                        items.append(item_data)

                if items:
                    cover_letter_data['sections'].append({
                        'title': 'General Items',
                        'items': items
                    })

            # Add summary information
            cover_letter_data['summary'] = self._generate_summary(cover_letter_data)

            return cover_letter_data

        except Exception as e:
            self.logger.error(f"Error extracting cover letter data: {str(e)}")
            # Return minimal data structure to prevent crashes
            return {
                'client_name': client_name,
                'draft_type': draft_type,
                'tax_year': tax_year,
                'current_date': datetime.now().strftime('%B %d, %Y'),
                'sections': [],
                'summary': {'total_sections': 0, 'total_items': 0,
                            'generated_date': datetime.now().strftime('%B %d, %Y')}
            }

    def _is_section_header(self, text):
        """Determine if text is likely a section header - FIXED VERSION"""
        # Common patterns for section headers
        patterns = [
            r'^[A-Z\s]+$',  # All caps
            r'^\d+\.\s+[A-Z]',  # Numbered sections
            r'^[A-Z][a-z]+\s+[A-Z]',  # Title case with capitals
            r'^[A-Z][A-Z\s]+:$',  # All caps ending with colon
        ]

        for pattern in patterns:
            if re.match(pattern, text):
                return True

        # Check for specific keywords
        header_keywords = [
            'ADJUSTMENTS', 'CORRECTIONS', 'NOTES', 'RECOMMENDATIONS',
            'ASSETS', 'LIABILITIES', 'REVENUE', 'EXPENSES', 'SUMMARY',
            'INCOME', 'DEDUCTIONS', 'CREDITS', 'SCHEDULES', 'FORMS',
            'SUPPORTING', 'DOCUMENTS', 'STATEMENTS', 'ANALYSIS'
        ]

        text_upper = text.upper()
        # Header if it's mostly one of these keywords
        for keyword in header_keywords:
            if keyword in text_upper and len(text.strip()) <= len(keyword) + 10:
                return True

        return False

    def _extract_item_details(self, row):
        """Extract additional details from row data - FIXED VERSION"""
        details = {}

        # Look for common columns with more flexibility
        amount_cols = ['Amount', 'amount', 'Value', 'value', 'Total', 'total', 'Cost', 'cost']
        reference_cols = ['Reference', 'reference', 'Ref', 'ref', 'ID', 'id']
        note_cols = ['Note', 'note', 'Notes', 'notes', 'Comment', 'comment', 'Comments', 'comments']
        status_cols = ['Status', 'status', 'State', 'state', 'Condition', 'condition']

        # Extract amount
        for col in amount_cols:
            if col in row.index and pd.notna(row[col]):
                try:
                    # Try to convert to number
                    amount_val = row[col]
                    if isinstance(amount_val, (int, float)):
                        details['amount'] = amount_val
                    else:
                        # Try to parse string amount
                        amount_str = str(amount_val).replace('$', '').replace(',', '').strip()
                        if amount_str.replace('.', '').replace('-', '').isdigit():
                            details['amount'] = float(amount_str)
                        else:
                            details['amount'] = str(amount_val)
                    break
                except:
                    details['amount'] = str(row[col])
                    break

        # Extract reference
        for col in reference_cols:
            if col in row.index and pd.notna(row[col]):
                details['reference'] = str(row[col])
                break

        # Extract note
        for col in note_cols:
            if col in row.index and pd.notna(row[col]):
                details['note'] = str(row[col])
                break

        # Extract status
        for col in status_cols:
            if col in row.index and pd.notna(row[col]):
                details['status'] = str(row[col])
                break

        return details

    def _generate_summary(self, cover_letter_data):
        """Generate summary information - FIXED VERSION"""
        total_sections = len(cover_letter_data['sections'])
        total_items = sum(len(section['items']) for section in cover_letter_data['sections'])

        return {
            'total_sections': total_sections,
            'total_items': total_items,
            'generated_date': cover_letter_data['current_date']
        }