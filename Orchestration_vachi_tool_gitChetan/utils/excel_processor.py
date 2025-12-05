import pandas as pd
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class ExcelProcessor:
    """Handles Excel file processing for different client types"""

    def __init__(self):
        # Based on Word Template Requirements image - using underscore format for placeholders
        self.client_type_columns = {
            'exempt_organization': [
                'Date', 'Client Name', 'Address', 'Fiscal Year', 'Fee', 'Service 1', 'Service 2'
            ],
            'individual': [
                'Date', 'Client Name', 'Street Address', 'City', 'State', 'ZIP Code', 'Tax Year', 'Fee'
            ],
            'business': [
                'Date', 'Client Name', 'Street Address', 'City', 'State', 'ZIP Code', 'Tax Year', 'Fee'
            ]
        }
        self.optional_columns = ['Service_1', 'Service_2', 'Service']
        self.column_mapping = {}

    def process_excel_file(self, file_path, client_type):
        """Process Excel file and extract client data based on client type"""
        try:
            # Read Excel file
            df = pd.read_excel(file_path, header=0)

            logger.debug(f"Excel file shape: {df.shape}")
            logger.debug(f"Excel columns: {list(df.columns)}")

            # Get expected columns for this client type
            expected_columns = self.client_type_columns.get(client_type, [])

            # Validate columns with flexible mapping
            self._validate_columns(df, expected_columns, client_type)

            # Process and clean data
            clients_data = []

            for index, row in df.iterrows():
                # Skip empty rows
                if row.isnull().all():
                    continue

                client_data = {}

                # Handle individual/business with combined address
                if client_type in ['individual', 'business'] and 'Address' in df.columns:
                    # Parse the combined address
                    address = row.get('Address', '')
                    if pd.notna(address):
                        parsed_address = self._parse_address(str(address))
                        client_data.update(parsed_address)

                # Process columns with mapping
                for expected_col in expected_columns:
                    # Skip address components if we already parsed them
                    if expected_col in ['Street Address', 'City', 'State', 'ZIP Code'] and 'Street Address' in client_data:
                        continue

                    # Get actual column name from mapping
                    actual_col = self.column_mapping.get(expected_col, expected_col)
                    value = row.get(actual_col, '')

                    # Handle NaN values
                    if pd.isna(value):
                        value = ''

                    # Format the value
                    formatted_value = self._format_field_value(expected_col, str(value).strip())
                    client_data[expected_col] = formatted_value

                # Validate required fields
                if self._validate_client_data(client_data, index + 2):
                    clients_data.append(client_data)
                    logger.debug(f"Added client: {client_data.get('Client Name', 'Unknown')}")

            logger.info(f"Successfully processed {len(clients_data)} clients from Excel file")
            return clients_data

        except Exception as e:
            logger.error(f"Error processing Excel file: {str(e)}")
            raise

    def _parse_address(self, address_string):
        """Parse a combined address string into components"""
        import re

        result = {
            'Street Address': '',
            'City': '',
            'State': '',
            'ZIP Code': ''
        }

        # Remove extra whitespace
        address = ' '.join(address_string.split())

        # Try to extract ZIP code (5 digits at the end)
        zip_pattern = r'\b(\d{5}(?:-\d{4})?)\b\s*$'
        zip_match = re.search(zip_pattern, address)
        if zip_match:
            result['ZIP Code'] = zip_match.group(1)
            address = address[:zip_match.start()].strip()

        # Try to extract state (2 letter abbreviation before ZIP)
        state_pattern = r'\b([A-Z]{2})\b\s*$'
        state_match = re.search(state_pattern, address)
        if state_match:
            result['State'] = state_match.group(1)
            address = address[:state_match.start()].strip()

        # Split remaining by comma or period
        parts = re.split(r'[,.]', address)

        if len(parts) >= 2:
            result['Street Address'] = parts[0].strip()
            result['City'] = parts[1].strip()
        elif len(parts) == 1:
            # Try to identify city by looking for common patterns
            # This is a simple heuristic - might need adjustment
            result['Street Address'] = parts[0].strip()

        return result

    def _validate_columns(self, df, expected_columns, client_type):
        """Validate that Excel file has required columns with flexible matching"""
        file_columns = df.columns.tolist()

        # Create mapping from expected to actual columns
        column_mapping = {}
        missing_columns = []

        for expected_col in expected_columns:
            found = False

            # Direct match first
            if expected_col in file_columns:
                column_mapping[expected_col] = expected_col
                found = True
            else:
                # Try flexible matching (remove client_type from the call)
                flexible_matches = self._get_flexible_column_matches(expected_col)  # FIXED: removed client_type

                for flexible_name in flexible_matches:
                    if flexible_name in file_columns:
                        column_mapping[expected_col] = flexible_name
                        found = True
                        logger.info(f"Mapped '{flexible_name}' to '{expected_col}'")
                        break

            if not found:
                # Special handling for individual/business address fields
                if client_type in ['individual', 'business']:
                    # If we have a combined Address field, we can parse it
                    if expected_col in ['Street Address', 'City', 'State', 'ZIP Code'] and 'Address' in file_columns:
                        column_mapping[expected_col] = 'Address'  # Will be parsed later
                        found = True
                    # Accept Fiscal Year as Tax Year
                    elif expected_col == 'Tax Year' and 'Fiscal Year' in file_columns:
                        column_mapping[expected_col] = 'Fiscal Year'
                        found = True

            if not found:
                missing_columns.append(expected_col)

        # Store mapping for later use
        self.column_mapping = column_mapping

        if missing_columns:
            # Only report as missing if we can't handle them
            real_missing = []
            for col in missing_columns:
                if not (col in ['Street Address', 'City', 'State', 'ZIP Code'] and 'Address' in column_mapping.values()):
                    real_missing.append(col)

            if real_missing:
                suggestion_text = self._generate_column_suggestions(real_missing, file_columns)
                raise ValueError(
                    f"Excel file is missing required columns for {client_type}:\n"
                    f"Missing: {', '.join(real_missing)}\n"
                    f"Found columns: {', '.join(file_columns)}\n"
                    f"{suggestion_text}"
                )

        # Log the final mapping
        logger.info(f"Column mapping created: {column_mapping}")

    def _get_flexible_column_matches(self, expected_column):
        """Get flexible column name variations"""
        variations = []

        if expected_column == 'Client Name':
            variations = ['Client Name', 'Client_Name', 'ClientName', 'Name']
        elif expected_column == 'Address':
            variations = ['Address', 'Client Address', 'Client_Address', 'Full Address']
        elif expected_column == 'Street Address':
            variations = ['Street Address', 'Street_Address', 'Address', 'Street']
        elif expected_column == 'City':
            variations = ['City']
        elif expected_column == 'State':
            variations = ['State', 'ST']
        elif expected_column == 'ZIP Code':
            variations = ['ZIP Code', 'ZIP_Code', 'Zip', 'Postal Code', 'ZipCode']
        elif expected_column == 'Fiscal Year':
            variations = ['Fiscal Year', 'Fiscal_Year', 'FY', 'Year']
        elif expected_column == 'Tax Year':
            variations = ['Tax Year', 'Tax_Year', 'TY', 'Year', 'Fiscal Year']
        elif expected_column == 'Service':
            variations = ['Service', 'Service 1', 'Service_1', 'Service1']
        elif expected_column == 'Service 1':
            variations = ['Service 1', 'Service_1', 'Service', 'Primary Service']
        elif expected_column == 'Service 2':
            variations = ['Service 2', 'Service_2', 'Secondary Service']
        elif expected_column == 'Fee':
            variations = ['Fee', 'Fees', 'Fee_Amount', 'Amount', '$ Fees']
        elif expected_column == 'Date':
            variations = ['Date', 'Document Date', 'Letter Date']
        else:
            variations = [expected_column]

        return variations

    def _generate_column_suggestions(self, missing_columns, file_columns):
        """Generate helpful suggestions for missing columns"""
        suggestions = []

        for missing in missing_columns:
            possible_matches = self._get_flexible_column_matches(missing)
            found_similar = []

            for file_col in file_columns:
                if any(similar.lower() in file_col.lower() or file_col.lower() in similar.lower()
                       for similar in possible_matches):
                    found_similar.append(file_col)

            if found_similar:
                suggestions.append(f"For '{missing}', did you mean: {', '.join(found_similar)}")

        if suggestions:
            return "\nSuggestions:\n" + "\n".join(suggestions)
        return ""

    def _format_field_value(self, field_name, value):
        """Format field values based on field type"""
        if not value or value.lower() == 'nan':
            return ''

        # Date formatting (for Date, Fiscal Year, and Tax Year)
        if 'Date' in field_name or 'Fiscal Year' in field_name or 'Tax Year' in field_name:
            try:
                # Check if it's already a datetime/timestamp object
                if pd.isna(value):
                    return ''

                # If it's a Timestamp or datetime object
                if hasattr(value, 'strftime'):
                    # Format as "Month Day, Year" for full dates
                    if 'Year' not in field_name:  # Regular Date field
                        return value.strftime('%B %d, %Y')
                    else:  # Fiscal Year or Tax Year
                        # For year fields, check if it's a full date or just a year
                        year_str = value.strftime('%Y-%m-%d')
                        if year_str.endswith('-12-31'):  # End of year date
                            return value.strftime('%B %d, %Y')  # "December 31, 2024"
                        elif year_str.endswith('-01-01'):  # Start of year date
                            return value.strftime('%B %d, %Y')  # "January 01, 2024"
                        else:
                            return value.strftime('%B %d, %Y')  # Full date format

                # If it's a string
                value_str = str(value).strip()

                # Try to parse as date first
                if '-' in value_str or '/' in value_str or ':' in value_str:
                    date_obj = pd.to_datetime(value_str, errors='coerce')
                    if not pd.isna(date_obj):
                        if 'Year' not in field_name:  # Regular Date field
                            return date_obj.strftime('%B %d, %Y')
                        else:  # Fiscal Year or Tax Year
                            return date_obj.strftime('%B %d, %Y')

                # If it's just a 4-digit year (for Tax Year or Fiscal Year)
                if ('Year' in field_name) and value_str.isdigit() and len(value_str) == 4:
                    # Return as "December 31, YYYY" for year-only values
                    return f"December 31, {value_str}"
                elif ('Year' in field_name) and value_str.isdigit() and len(value_str) == 2:
                    # Convert 2-digit year to 4-digit
                    year_int = int(value_str)
                    if year_int < 50:
                        return f"December 31, 20{value_str}"
                    else:
                        return f"December 31, 19{value_str}"

                return value_str
            except Exception as e:
                logger.warning(f"Could not format date/year field {field_name}: {e}")
                return str(value)

        # Fee formatting
        elif 'Fee' in field_name or 'Amount' in field_name:
            try:
                # Remove any existing currency symbols and commas
                clean_value = str(value).replace('$', '').replace(',', '').strip()
                if clean_value and clean_value.replace('.', '').isdigit():
                    # Convert to float and format as currency
                    amount = float(clean_value)
                    return f"${amount:,.0f}"
                return value
            except:
                return value

        return value

    def _validate_client_data(self, client_data, row_number):
        """Validate individual client data based on original workflow requirements"""
        # Based on original workflow - only Client Name is truly required
        core_required = ['Client Name']

        missing_required = []
        for field in core_required:
            value = client_data.get(field, '').strip()
            if not value or value.lower() in ['', 'nan', 'none']:
                missing_required.append(field)

        if missing_required:
            logger.warning(f"Row {row_number}: Missing required fields: {', '.join(missing_required)}")
            return False

        logger.debug(f"Row {row_number}: Validation passed for client '{client_data.get('Client Name', '')}'")
        return True

    def get_sample_excel_data(self, client_type):
        """Generate sample Excel data structure for download"""
        columns = self.client_type_columns.get(client_type, [])

        # Create sample data
        sample_data = {}
        for col in columns:
            if col == 'Client Name':
                sample_data[col] = 'John Doe'
            elif col == 'Address':
                sample_data[col] = '123 Main St, City, State 12345'
            elif col == 'Service':
                sample_data[col] = 'Tax preparation and filing'
            elif col == 'Service 1':
                sample_data[col] = 'Tax preparation'
            elif col == 'Service 2':
                sample_data[col] = 'Tax filing'
            elif col == 'Fiscal Year':
                sample_data[col] = '2024'
            elif col == 'Fee':
                sample_data[col] = '1500'
            elif col == 'Date':
                sample_data[col] = datetime.now().strftime('%B %d, %Y')
            else:
                sample_data[col] = 'Sample Value'

        return pd.DataFrame([sample_data])

    def create_excel_template(self, client_type, output_path):
        """Create an Excel template file for the specified client type"""
        try:
            sample_df = self.get_sample_excel_data(client_type)

            # Create Excel file with formatting
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                sample_df.to_excel(writer, index=False, sheet_name=f'{client_type}_template')

                # Get the worksheet to apply formatting
                worksheet = writer.sheets[f'{client_type}_template']

                # Auto-adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter

                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass

                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width

            logger.info(f"Created Excel template: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Error creating Excel template: {str(e)}")
            raise