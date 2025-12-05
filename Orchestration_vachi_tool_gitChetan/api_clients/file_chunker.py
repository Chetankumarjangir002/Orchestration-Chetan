"""
File Chunker Utility for Large File Processing

Handles chunking of large files (>25MB) into smaller pieces for API processing.
Supports: Excel (.xlsx, .xls), CSV, PDF, ZIP files

Usage:
    from file_chunker import FileChunker

    chunker = FileChunker(chunk_size_mb=25)
    result = chunker.chunk_file("/path/to/large_file.xlsx")

    if result['needs_chunking']:
        for chunk_path in result['chunks']:
            # Process each chunk
            pass
    else:
        # Process original file
        pass
"""

import os
import logging
import tempfile
import zipfile
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum

# Data processing
import pandas as pd
from openpyxl import load_workbook

# PDF processing
from PyPDF2 import PdfReader, PdfWriter

logger = logging.getLogger(__name__)


class FileType(Enum):
    """Supported file types for chunking"""
    EXCEL = "excel"
    CSV = "csv"
    PDF = "pdf"
    ZIP = "zip"
    UNKNOWN = "unknown"


@dataclass
class ChunkResult:
    """Result of chunking operation"""
    original_file: str
    original_size_mb: float
    file_type: str  # String for JSON serialization
    needs_chunking: bool
    chunks: List[str]
    chunk_count: int
    chunk_metadata: List[Dict[str, Any]]
    temp_dir: Optional[str]
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


class FileChunker:
    """
    Universal file chunker for large file processing.

    Splits large files into smaller chunks that can be processed
    individually by APIs with size limits.
    """

    # Default configuration
    DEFAULT_CHUNK_SIZE_MB = 25  # 25MB per chunk
    DEFAULT_CHUNK_ROWS = 50000  # 50k rows per chunk for tabular data
    DEFAULT_CHUNK_PAGES = 50    # 50 pages per chunk for PDFs

    # File extension mapping
    EXTENSION_MAP = {
        '.xlsx': FileType.EXCEL,
        '.xls': FileType.EXCEL,
        '.xlsm': FileType.EXCEL,
        '.csv': FileType.CSV,
        '.tsv': FileType.CSV,
        '.pdf': FileType.PDF,
        '.zip': FileType.ZIP,
    }

    def __init__(
        self,
        chunk_size_mb: float = DEFAULT_CHUNK_SIZE_MB,
        chunk_rows: int = DEFAULT_CHUNK_ROWS,
        chunk_pages: int = DEFAULT_CHUNK_PAGES,
        temp_dir: Optional[str] = None
    ):
        """
        Initialize FileChunker.

        Args:
            chunk_size_mb: Target size for each chunk in MB
            chunk_rows: Max rows per chunk for Excel/CSV
            chunk_pages: Max pages per chunk for PDF
            temp_dir: Directory for temporary chunk files
        """
        self.chunk_size_mb = chunk_size_mb
        self.chunk_size_bytes = int(chunk_size_mb * 1024 * 1024)
        self.chunk_rows = chunk_rows
        self.chunk_pages = chunk_pages
        self.temp_dir = temp_dir or tempfile.gettempdir()

        logger.info(f"FileChunker initialized: {chunk_size_mb}MB chunks, {chunk_rows} rows, {chunk_pages} pages")

    def get_file_type(self, file_path: str) -> FileType:
        """Determine file type from extension"""
        ext = Path(file_path).suffix.lower()
        return self.EXTENSION_MAP.get(ext, FileType.UNKNOWN)

    def get_file_size_mb(self, file_path: str) -> float:
        """Get file size in MB"""
        return os.path.getsize(file_path) / (1024 * 1024)

    def needs_chunking(self, file_path: str) -> bool:
        """Check if file needs to be chunked based on size"""
        size_mb = self.get_file_size_mb(file_path)
        return size_mb > self.chunk_size_mb

    def chunk_file(self, file_path: str, force_chunk: bool = False) -> ChunkResult:
        """
        Main entry point - chunk any supported file type.

        Args:
            file_path: Path to the file to chunk
            force_chunk: Force chunking even if file is small

        Returns:
            ChunkResult with chunk information
        """
        if not os.path.exists(file_path):
            return ChunkResult(
                original_file=file_path,
                original_size_mb=0,
                file_type=FileType.UNKNOWN.value,
                needs_chunking=False,
                chunks=[],
                chunk_count=0,
                chunk_metadata=[],
                temp_dir=None,
                error=f"File not found: {file_path}"
            )

        file_type = self.get_file_type(file_path)
        size_mb = self.get_file_size_mb(file_path)

        logger.info(f"📁 Processing file: {file_path}")
        logger.info(f"   Type: {file_type.value}, Size: {size_mb:.2f}MB")

        # Check if chunking is needed
        if not force_chunk and not self.needs_chunking(file_path):
            logger.info(f"   ✅ File is small enough ({size_mb:.2f}MB), no chunking needed")
            return ChunkResult(
                original_file=file_path,
                original_size_mb=size_mb,
                file_type=file_type.value,
                needs_chunking=False,
                chunks=[file_path],  # Return original file
                chunk_count=1,
                chunk_metadata=[{'original': True, 'index': 0}],
                temp_dir=None
            )

        # Route to appropriate chunker
        try:
            if file_type == FileType.EXCEL:
                return self._chunk_excel(file_path, size_mb)
            elif file_type == FileType.CSV:
                return self._chunk_csv(file_path, size_mb)
            elif file_type == FileType.PDF:
                return self._chunk_pdf(file_path, size_mb)
            elif file_type == FileType.ZIP:
                return self._chunk_zip(file_path, size_mb)
            else:
                logger.warning(f"   ⚠️ Unsupported file type: {file_type.value}")
                return ChunkResult(
                    original_file=file_path,
                    original_size_mb=size_mb,
                    file_type=file_type.value,
                    needs_chunking=False,
                    chunks=[file_path],
                    chunk_count=1,
                    chunk_metadata=[{'original': True, 'unsupported': True}],
                    temp_dir=None,
                    error=f"Unsupported file type for chunking: {file_type.value}"
                )
        except Exception as e:
            logger.error(f"   ❌ Chunking failed: {e}", exc_info=True)
            return ChunkResult(
                original_file=file_path,
                original_size_mb=size_mb,
                file_type=file_type.value,
                needs_chunking=True,
                chunks=[],
                chunk_count=0,
                chunk_metadata=[],
                temp_dir=None,
                error=str(e)
            )

    def _chunk_excel(self, file_path: str, size_mb: float) -> ChunkResult:
        """
        Chunk Excel file by rows.

        Strategy:
        1. Read all sheets
        2. For each sheet, split into row-based chunks
        3. Preserve headers in each chunk
        """
        logger.info(f"   📊 Chunking Excel file ({size_mb:.2f}MB)...")

        # Create temp directory for chunks
        base_name = Path(file_path).stem
        chunk_dir = Path(self.temp_dir) / f"chunks_{base_name}_{os.getpid()}"
        chunk_dir.mkdir(parents=True, exist_ok=True)

        chunks = []
        chunk_metadata = []

        try:
            # Load workbook to get sheet names
            wb = load_workbook(file_path, read_only=True, data_only=True)
            sheet_names = wb.sheetnames
            wb.close()

            chunk_index = 0

            for sheet_name in sheet_names:
                logger.info(f"      Processing sheet: {sheet_name}")

                # Read sheet with pandas for easier row manipulation
                try:
                    df = pd.read_excel(file_path, sheet_name=sheet_name, engine='openpyxl')
                except Exception as e:
                    logger.warning(f"      Failed to read sheet '{sheet_name}': {e}")
                    continue

                total_rows = len(df)

                if total_rows == 0:
                    logger.info(f"      Sheet '{sheet_name}' is empty, skipping")
                    continue

                # Calculate number of chunks needed for this sheet
                num_chunks = max(1, (total_rows + self.chunk_rows - 1) // self.chunk_rows)

                logger.info(f"      Rows: {total_rows}, Chunks needed: {num_chunks}")

                for i in range(num_chunks):
                    start_row = i * self.chunk_rows
                    end_row = min((i + 1) * self.chunk_rows, total_rows)

                    # Extract chunk data
                    chunk_df = df.iloc[start_row:end_row].copy()

                    # Create chunk filename
                    safe_sheet_name = "".join(c if c.isalnum() else "_" for c in sheet_name)
                    chunk_filename = f"{base_name}_chunk{chunk_index:03d}_{safe_sheet_name}.xlsx"
                    chunk_path = chunk_dir / chunk_filename

                    # Write chunk to new Excel file
                    chunk_df.to_excel(str(chunk_path), sheet_name=sheet_name, index=False)

                    chunks.append(str(chunk_path))
                    chunk_metadata.append({
                        'index': chunk_index,
                        'sheet_name': sheet_name,
                        'start_row': start_row,
                        'end_row': end_row,
                        'row_count': end_row - start_row,
                        'chunk_size_mb': self.get_file_size_mb(str(chunk_path))
                    })

                    logger.info(f"      ✓ Chunk {chunk_index}: rows {start_row}-{end_row} ({chunk_metadata[-1]['chunk_size_mb']:.2f}MB)")
                    chunk_index += 1

            logger.info(f"   ✅ Excel chunking complete: {len(chunks)} chunks created")

            return ChunkResult(
                original_file=file_path,
                original_size_mb=size_mb,
                file_type=FileType.EXCEL.value,
                needs_chunking=True,
                chunks=chunks,
                chunk_count=len(chunks),
                chunk_metadata=chunk_metadata,
                temp_dir=str(chunk_dir)
            )

        except Exception as e:
            # Cleanup on error
            if chunk_dir.exists():
                shutil.rmtree(chunk_dir, ignore_errors=True)
            raise

    def _chunk_csv(self, file_path: str, size_mb: float) -> ChunkResult:
        """
        Chunk CSV file by rows.

        Strategy:
        1. Read CSV in chunks using pandas
        2. Preserve header row in each chunk
        3. Write each chunk to separate CSV
        """
        logger.info(f"   📋 Chunking CSV file ({size_mb:.2f}MB)...")

        base_name = Path(file_path).stem
        chunk_dir = Path(self.temp_dir) / f"chunks_{base_name}_{os.getpid()}"
        chunk_dir.mkdir(parents=True, exist_ok=True)

        chunks = []
        chunk_metadata = []

        try:
            # Detect delimiter
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                first_line = f.readline()
                delimiter = '\t' if '\t' in first_line else ','

            # Read CSV in chunks
            chunk_index = 0
            total_rows_processed = 0

            for chunk_df in pd.read_csv(
                file_path,
                chunksize=self.chunk_rows,
                delimiter=delimiter,
                low_memory=False,
                encoding='utf-8',
                encoding_errors='ignore'
            ):
                chunk_filename = f"{base_name}_chunk{chunk_index:03d}.csv"
                chunk_path = chunk_dir / chunk_filename

                # Write chunk (header included automatically)
                chunk_df.to_csv(str(chunk_path), index=False)

                row_count = len(chunk_df)
                chunk_size = self.get_file_size_mb(str(chunk_path))

                chunks.append(str(chunk_path))
                chunk_metadata.append({
                    'index': chunk_index,
                    'start_row': total_rows_processed,
                    'end_row': total_rows_processed + row_count,
                    'row_count': row_count,
                    'chunk_size_mb': chunk_size
                })

                logger.info(f"      ✓ Chunk {chunk_index}: {row_count} rows ({chunk_size:.2f}MB)")

                total_rows_processed += row_count
                chunk_index += 1

            logger.info(f"   ✅ CSV chunking complete: {len(chunks)} chunks, {total_rows_processed} total rows")

            return ChunkResult(
                original_file=file_path,
                original_size_mb=size_mb,
                file_type=FileType.CSV.value,
                needs_chunking=True,
                chunks=chunks,
                chunk_count=len(chunks),
                chunk_metadata=chunk_metadata,
                temp_dir=str(chunk_dir)
            )

        except Exception as e:
            if chunk_dir.exists():
                shutil.rmtree(chunk_dir, ignore_errors=True)
            raise

    def _chunk_pdf(self, file_path: str, size_mb: float) -> ChunkResult:
        """
        Chunk PDF file by pages.

        Strategy:
        1. Split PDF into page ranges
        2. Each chunk contains N pages
        3. Preserve PDF structure in each chunk
        """
        logger.info(f"   📄 Chunking PDF file ({size_mb:.2f}MB)...")

        base_name = Path(file_path).stem
        chunk_dir = Path(self.temp_dir) / f"chunks_{base_name}_{os.getpid()}"
        chunk_dir.mkdir(parents=True, exist_ok=True)

        chunks = []
        chunk_metadata = []

        try:
            # Open PDF
            reader = PdfReader(file_path)
            total_pages = len(reader.pages)

            logger.info(f"      Total pages: {total_pages}")

            # Calculate chunks
            num_chunks = max(1, (total_pages + self.chunk_pages - 1) // self.chunk_pages)

            for i in range(num_chunks):
                start_page = i * self.chunk_pages
                end_page = min((i + 1) * self.chunk_pages, total_pages)

                # Create new PDF writer for this chunk
                writer = PdfWriter()

                # Add pages to chunk
                for page_num in range(start_page, end_page):
                    writer.add_page(reader.pages[page_num])

                # Write chunk file
                chunk_filename = f"{base_name}_chunk{i:03d}_pages{start_page+1}-{end_page}.pdf"
                chunk_path = chunk_dir / chunk_filename

                with open(str(chunk_path), 'wb') as f:
                    writer.write(f)

                chunk_size = self.get_file_size_mb(str(chunk_path))

                chunks.append(str(chunk_path))
                chunk_metadata.append({
                    'index': i,
                    'start_page': start_page + 1,  # 1-indexed for display
                    'end_page': end_page,
                    'page_count': end_page - start_page,
                    'chunk_size_mb': chunk_size
                })

                logger.info(f"      ✓ Chunk {i}: pages {start_page+1}-{end_page} ({chunk_size:.2f}MB)")

            logger.info(f"   ✅ PDF chunking complete: {len(chunks)} chunks")

            return ChunkResult(
                original_file=file_path,
                original_size_mb=size_mb,
                file_type=FileType.PDF.value,
                needs_chunking=True,
                chunks=chunks,
                chunk_count=len(chunks),
                chunk_metadata=chunk_metadata,
                temp_dir=str(chunk_dir)
            )

        except Exception as e:
            if chunk_dir.exists():
                shutil.rmtree(chunk_dir, ignore_errors=True)
            raise

    def _chunk_zip(self, file_path: str, size_mb: float) -> ChunkResult:
        """
        Chunk ZIP file by extracting and chunking contents.

        Strategy:
        1. Extract ZIP contents
        2. Group files into chunks by size
        3. Create new ZIP for each chunk OR chunk individual large files
        """
        logger.info(f"   📦 Chunking ZIP file ({size_mb:.2f}MB)...")

        base_name = Path(file_path).stem
        chunk_dir = Path(self.temp_dir) / f"chunks_{base_name}_{os.getpid()}"
        extract_dir = chunk_dir / "extracted"
        chunk_dir.mkdir(parents=True, exist_ok=True)
        extract_dir.mkdir(parents=True, exist_ok=True)

        chunks = []
        chunk_metadata = []

        try:
            # Extract ZIP
            with zipfile.ZipFile(file_path, 'r') as zf:
                zf.extractall(str(extract_dir))
                file_list = zf.namelist()

            logger.info(f"      Extracted {len(file_list)} items")

            # Get all extracted files with their sizes
            extracted_files = []
            for root, dirs, files in os.walk(extract_dir):
                for file in files:
                    full_path = Path(root) / file
                    rel_path = full_path.relative_to(extract_dir)
                    file_size = full_path.stat().st_size
                    extracted_files.append({
                        'path': str(full_path),
                        'rel_path': str(rel_path),
                        'size': file_size,
                        'size_mb': file_size / (1024 * 1024)
                    })

            # Sort by size (largest first for better packing)
            extracted_files.sort(key=lambda x: x['size'], reverse=True)

            # Strategy: Group files into chunks by cumulative size
            current_chunk_files = []
            current_chunk_size = 0
            chunk_index = 0

            for file_info in extracted_files:
                # Check if single file is too large
                if file_info['size_mb'] > self.chunk_size_mb:
                    # This file alone is too large - try to chunk it
                    file_type = self.get_file_type(file_info['path'])

                    if file_type in [FileType.EXCEL, FileType.CSV, FileType.PDF]:
                        logger.info(f"      Large file detected: {file_info['rel_path']} ({file_info['size_mb']:.2f}MB)")

                        # Recursively chunk the large file
                        sub_result = self.chunk_file(file_info['path'], force_chunk=True)

                        if sub_result.chunks and not sub_result.error:
                            for sub_chunk in sub_result.chunks:
                                chunks.append(sub_chunk)
                                chunk_metadata.append({
                                    'index': chunk_index,
                                    'type': 'sub_chunk',
                                    'original_file': file_info['rel_path'],
                                    'chunk_path': sub_chunk,
                                    'chunk_size_mb': self.get_file_size_mb(sub_chunk)
                                })
                                chunk_index += 1
                            continue

                    # Can't chunk - add as single file chunk
                    logger.warning(f"      Cannot chunk large file: {file_info['rel_path']}")

                # Add to current chunk if it fits
                if current_chunk_size + file_info['size'] > self.chunk_size_bytes and current_chunk_files:
                    # Save current chunk as ZIP
                    chunk_zip_path = self._create_chunk_zip(
                        chunk_dir, base_name, chunk_index, current_chunk_files, extract_dir
                    )
                    chunks.append(chunk_zip_path)
                    chunk_metadata.append({
                        'index': chunk_index,
                        'type': 'zip_chunk',
                        'file_count': len(current_chunk_files),
                        'files': [f['rel_path'] for f in current_chunk_files],
                        'chunk_size_mb': self.get_file_size_mb(chunk_zip_path)
                    })

                    logger.info(f"      ✓ ZIP chunk {chunk_index}: {len(current_chunk_files)} files")

                    chunk_index += 1
                    current_chunk_files = []
                    current_chunk_size = 0

                current_chunk_files.append(file_info)
                current_chunk_size += file_info['size']

            # Save remaining files as final chunk
            if current_chunk_files:
                chunk_zip_path = self._create_chunk_zip(
                    chunk_dir, base_name, chunk_index, current_chunk_files, extract_dir
                )
                chunks.append(chunk_zip_path)
                chunk_metadata.append({
                    'index': chunk_index,
                    'type': 'zip_chunk',
                    'file_count': len(current_chunk_files),
                    'files': [f['rel_path'] for f in current_chunk_files],
                    'chunk_size_mb': self.get_file_size_mb(chunk_zip_path)
                })
                logger.info(f"      ✓ ZIP chunk {chunk_index}: {len(current_chunk_files)} files")

            # Cleanup extracted files
            shutil.rmtree(extract_dir, ignore_errors=True)

            logger.info(f"   ✅ ZIP chunking complete: {len(chunks)} chunks")

            return ChunkResult(
                original_file=file_path,
                original_size_mb=size_mb,
                file_type=FileType.ZIP.value,
                needs_chunking=True,
                chunks=chunks,
                chunk_count=len(chunks),
                chunk_metadata=chunk_metadata,
                temp_dir=str(chunk_dir)
            )

        except Exception as e:
            if chunk_dir.exists():
                shutil.rmtree(chunk_dir, ignore_errors=True)
            raise

    def _create_chunk_zip(
        self,
        chunk_dir: Path,
        base_name: str,
        chunk_index: int,
        files: List[Dict],
        extract_dir: Path
    ) -> str:
        """Create a ZIP file containing the specified files"""
        chunk_filename = f"{base_name}_chunk{chunk_index:03d}.zip"
        chunk_path = chunk_dir / chunk_filename

        with zipfile.ZipFile(str(chunk_path), 'w', zipfile.ZIP_DEFLATED) as zf:
            for file_info in files:
                zf.write(file_info['path'], file_info['rel_path'])

        return str(chunk_path)

    def cleanup_chunks(self, chunk_result: ChunkResult) -> None:
        """
        Clean up temporary chunk files after processing.

        Args:
            chunk_result: Result from chunk_file()
        """
        if chunk_result.temp_dir and os.path.exists(chunk_result.temp_dir):
            try:
                shutil.rmtree(chunk_result.temp_dir)
                logger.info(f"🧹 Cleaned up temp directory: {chunk_result.temp_dir}")
            except Exception as e:
                logger.warning(f"Failed to cleanup {chunk_result.temp_dir}: {e}")

    def cleanup_by_path(self, temp_dir: str) -> None:
        """
        Clean up temporary chunk files by path.

        Args:
            temp_dir: Path to temp directory
        """
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
                logger.info(f"🧹 Cleaned up temp directory: {temp_dir}")
            except Exception as e:
                logger.warning(f"Failed to cleanup {temp_dir}: {e}")


def merge_chunk_results(
    chunk_results: List[Dict[str, Any]],
    file_type: str
) -> Dict[str, Any]:
    """
    Merge results from multiple chunk operations.

    Args:
        chunk_results: List of results from processing each chunk
        file_type: Type of file that was chunked (excel, csv, pdf, zip)

    Returns:
        Merged result dictionary
    """
    if not chunk_results:
        return {'success': False, 'error': 'No chunk results to merge'}

    # Check success status
    successful_chunks = [r for r in chunk_results if r.get('success', False)]
    failed_chunks = [r for r in chunk_results if not r.get('success', False)]

    merged = {
        'success': len(failed_chunks) == 0,
        'chunk_count': len(chunk_results),
        'chunks_processed': len(successful_chunks),
        'chunks_failed': len(failed_chunks),
        'partial_success': len(successful_chunks) > 0 and len(failed_chunks) > 0,
        'results': chunk_results
    }

    # Collect all errors
    if failed_chunks:
        merged['errors'] = [r.get('error', 'Unknown error') for r in failed_chunks]

    # Type-specific merging
    if file_type in ['excel', 'csv']:
        # Merge tabular data results
        total_rows = sum(r.get('rows_processed', 0) for r in successful_chunks)
        merged['total_rows_processed'] = total_rows

    elif file_type == 'pdf':
        # Merge PDF results
        total_pages = sum(r.get('pages_processed', 0) for r in successful_chunks)
        merged['total_pages_processed'] = total_pages

    # Collect all download URLs
    all_download_urls = []
    for r in successful_chunks:
        if 'download_urls' in r:
            all_download_urls.extend(r['download_urls'])
        if 'download_url' in r:
            all_download_urls.append(r['download_url'])

    if all_download_urls:
        merged['download_urls'] = all_download_urls

    # Collect all generated files
    all_files = []
    for r in successful_chunks:
        if 'generated_files' in r:
            all_files.extend(r['generated_files'])
        if 'result' in r and isinstance(r['result'], dict):
            if 'generated_files' in r['result']:
                all_files.extend(r['result']['generated_files'])

    if all_files:
        merged['generated_files'] = all_files

    return merged


# Convenience functions for direct use
def chunk_file(file_path: str, chunk_size_mb: float = 25) -> ChunkResult:
    """
    Convenience function to chunk a file.

    Args:
        file_path: Path to file
        chunk_size_mb: Target chunk size in MB

    Returns:
        ChunkResult
    """
    chunker = FileChunker(chunk_size_mb=chunk_size_mb)
    return chunker.chunk_file(file_path)


def needs_chunking(file_path: str, threshold_mb: float = 25) -> bool:
    """
    Check if file needs chunking.

    Args:
        file_path: Path to file
        threshold_mb: Size threshold in MB

    Returns:
        True if file is larger than threshold
    """
    if not os.path.exists(file_path):
        return False
    return os.path.getsize(file_path) / (1024 * 1024) > threshold_mb


def get_file_size_mb(file_path: str) -> float:
    """Get file size in MB"""
    if not os.path.exists(file_path):
        return 0
    return os.path.getsize(file_path) / (1024 * 1024)


# Example usage and testing
if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO, format='%(message)s')

    if len(sys.argv) < 2:
        print("Usage: python file_chunker.py <file_path> [chunk_size_mb]")
        print("\nSupported file types: .xlsx, .xls, .csv, .pdf, .zip")
        sys.exit(1)

    file_path = sys.argv[1]
    chunk_size = float(sys.argv[2]) if len(sys.argv) > 2 else 25

    print(f"\n{'='*60}")
    print(f"File Chunker Test")
    print(f"{'='*60}")
    print(f"File: {file_path}")
    print(f"Chunk size: {chunk_size}MB")
    print(f"{'='*60}\n")

    chunker = FileChunker(chunk_size_mb=chunk_size)
    result = chunker.chunk_file(file_path)

    print(f"\n{'='*60}")
    print(f"Result:")
    print(f"{'='*60}")
    print(f"Original file: {result.original_file}")
    print(f"Original size: {result.original_size_mb:.2f}MB")
    print(f"File type: {result.file_type}")
    print(f"Needs chunking: {result.needs_chunking}")
    print(f"Chunk count: {result.chunk_count}")

    if result.error:
        print(f"Error: {result.error}")

    if result.chunks:
        print(f"\nChunks:")
        for i, (chunk, meta) in enumerate(zip(result.chunks, result.chunk_metadata)):
            print(f"  [{i}] {Path(chunk).name}")
            print(f"      Metadata: {meta}")

    # Cleanup prompt
    if result.temp_dir:
        response = input(f"\nCleanup temp files at {result.temp_dir}? (y/n): ")
        if response.lower() == 'y':
            chunker.cleanup_chunks(result)
