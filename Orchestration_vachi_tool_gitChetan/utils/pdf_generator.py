import os
import logging
from docx import Document
import tempfile
import subprocess
from datetime import datetime
import platform

logger = logging.getLogger(__name__)


class PDFGenerator:
    """Handles PDF generation from Word documents"""

    def __init__(self):
        # Prioritize docx2pdf on Windows
        if platform.system() == 'Windows':
            self.conversion_methods = ['docx2pdf', 'libreoffice']
        else:
            self.conversion_methods = ['libreoffice', 'docx2pdf', 'pandoc']

    def convert_docx_to_pdf(self, docx_path, pdf_path):
        """
        Convert Word document to PDF using available conversion methods

        Args:
            docx_path (str): Path to input Word document
            pdf_path (str): Path to save PDF output

        Returns:
            bool: True if conversion successful, False otherwise
        """
        for method in self.conversion_methods:
            try:
                if method == 'docx2pdf':
                    if self._convert_with_docx2pdf(docx_path, pdf_path):
                        logger.info(f"Successfully converted to PDF using docx2pdf: {pdf_path}")
                        return True
                elif method == 'libreoffice':
                    if self._convert_with_libreoffice(docx_path, pdf_path):
                        logger.info(f"Successfully converted to PDF using LibreOffice: {pdf_path}")
                        return True
                elif method == 'pandoc':
                    if self._convert_with_pandoc(docx_path, pdf_path):
                        logger.info(f"Successfully converted to PDF using pandoc: {pdf_path}")
                        return True
            except Exception as e:
                logger.warning(f"Failed to convert with {method}: {str(e)}")
                continue

        logger.error("All PDF conversion methods failed")
        return False

    def _convert_with_docx2pdf(self, docx_path, pdf_path):
        """Convert using python-docx2pdf library - Works best on Windows"""
        try:
            from docx2pdf import convert

            # Ensure the output directory exists
            output_dir = os.path.dirname(pdf_path)
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            # On Windows, docx2pdf requires Microsoft Word
            if platform.system() == 'Windows':
                try:
                    # Convert directly to the target path
                    convert(docx_path, pdf_path)

                    # Verify the file was created
                    if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
                        return True
                    else:
                        logger.warning("docx2pdf created an empty or missing file")
                        return False

                except Exception as e:
                    logger.warning(f"docx2pdf conversion error on Windows: {str(e)}")

                    # Fallback: Try using comtypes directly
                    try:
                        import comtypes.client

                        # Get absolute paths
                        docx_path = os.path.abspath(docx_path)
                        pdf_path = os.path.abspath(pdf_path)

                        # Create Word COM object
                        word = comtypes.client.CreateObject('Word.Application')
                        word.Visible = False

                        try:
                            # Open the document
                            doc = word.Documents.Open(docx_path)

                            # Save as PDF (FileFormat=17 for PDF)
                            doc.SaveAs2(pdf_path, FileFormat=17)
                            doc.Close()

                            return os.path.exists(pdf_path)

                        finally:
                            word.Quit()

                    except Exception as com_error:
                        logger.warning(f"COM automation failed: {str(com_error)}")
                        return False
            else:
                # For non-Windows systems, try basic conversion
                convert(docx_path, pdf_path)
                return os.path.exists(pdf_path)

        except ImportError:
            logger.warning("docx2pdf library not available")
            return False
        except Exception as e:
            logger.warning(f"docx2pdf conversion error: {str(e)}")
            return False

    def _convert_with_libreoffice(self, docx_path, pdf_path):
        """Convert using LibreOffice command line"""
        try:
            # Get output directory
            output_dir = os.path.dirname(pdf_path)

            # Different command for Windows
            if platform.system() == 'Windows':
                # Try common LibreOffice installation paths
                libreoffice_paths = [
                    r"C:\Program Files\LibreOffice\program\soffice.exe",
                    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
                    "soffice"
                ]

                for soffice_path in libreoffice_paths:
                    if os.path.exists(soffice_path) or soffice_path == "soffice":
                        try:
                            cmd = [
                                soffice_path, '--headless', '--convert-to', 'pdf',
                                '--outdir', output_dir, docx_path
                            ]

                            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

                            if result.returncode == 0:
                                # LibreOffice creates PDF with same name as input file
                                docx_filename = os.path.basename(docx_path)
                                generated_pdf = os.path.join(output_dir, docx_filename.replace('.docx', '.pdf'))

                                # Rename to desired output path if needed
                                if os.path.exists(generated_pdf):
                                    if generated_pdf != pdf_path:
                                        os.rename(generated_pdf, pdf_path)
                                    return True
                        except:
                            continue
            else:
                # Unix/Linux/Mac command
                cmd = [
                    'libreoffice', '--headless', '--convert-to', 'pdf',
                    '--outdir', output_dir, docx_path
                ]

                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

                if result.returncode == 0:
                    docx_filename = os.path.basename(docx_path)
                    generated_pdf = os.path.join(output_dir, docx_filename.replace('.docx', '.pdf'))

                    if os.path.exists(generated_pdf) and generated_pdf != pdf_path:
                        os.rename(generated_pdf, pdf_path)

                    return os.path.exists(pdf_path)

            return False

        except subprocess.TimeoutExpired:
            logger.warning("LibreOffice conversion timed out")
            return False
        except FileNotFoundError:
            logger.warning("LibreOffice not found in PATH")
            return False
        except Exception as e:
            logger.warning(f"LibreOffice conversion error: {str(e)}")
            return False

    def _convert_with_pandoc(self, docx_path, pdf_path):
        """Convert using pandoc (requires pandoc and latex) - Not recommended for Windows"""
        if platform.system() == 'Windows':
            logger.warning("Pandoc conversion not recommended on Windows")
            return False

        try:
            cmd = ['pandoc', docx_path, '-o', pdf_path]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

            return result.returncode == 0 and os.path.exists(pdf_path)

        except subprocess.TimeoutExpired:
            logger.warning("Pandoc conversion timed out")
            return False
        except FileNotFoundError:
            logger.warning("Pandoc not found in PATH")
            return False
        except Exception as e:
            logger.warning(f"Pandoc conversion error: {str(e)}")
            return False

    def is_pdf_conversion_available(self):
        """Check if PDF conversion is available"""
        # Check for Microsoft Word on Windows
        if platform.system() == 'Windows':
            try:
                import comtypes.client
                word = comtypes.client.CreateObject('Word.Application')
                word.Quit()
                return True
            except:
                pass

        # Check for docx2pdf
        try:
            import docx2pdf
            return True
        except ImportError:
            pass

        # Check for LibreOffice
        if platform.system() == 'Windows':
            libreoffice_paths = [
                r"C:\Program Files\LibreOffice\program\soffice.exe",
                r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"
            ]
            for path in libreoffice_paths:
                if os.path.exists(path):
                    return True
        else:
            try:
                subprocess.run(['libreoffice', '--version'], capture_output=True, timeout=5)
                return True
            except:
                pass

        return False