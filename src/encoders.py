import os
import struct
from io import BytesIO

# TODO: this requires some finesse - research where each of the
def encode_notebook(notebook, output_path):
    """Re-encodes a Supernote notebook file.

    This function takes a Notebook object and writes it to a file in the Supernote format.

    Parameters
    ----------
    notebook : Notebook
        The notebook object to encode
    output_path : str
        The path to write the encoded notebook to

    Returns
    -------
    None
    """
    # Create a BytesIO object to write to
    with open(output_path, 'wb') as f:
        f.write(notebook.get_type().encode())
        # Write signature
        if notebook.get_signature().startswith('SN_FILE_ASA'):
            # Original Supernote
            f.write(notebook.get_signature().encode())
        else:
            # Supernote X-series
            f.write(notebook.get_signature().encode())



        exclude_fields = ["MODULE_LABEL", "APP_VERSION", "PDFSTYLE", "PDFSTYLEMD5", "STYLEUSAGETYPE", "HIGHLIGHTINFO"]
        # Write header metadata
        header_metadata = notebook.get_metadata().header
        header_metadata["FILE_RECOGN_LANGUAGE"] = "none"
        header_metadata["FILE_RECOGN_TYPE"] = 0
        header_metadata_str = ''.join([f'<{k}:{v}>' for k, v in header_metadata.items() if k not in exclude_fields])
        header_metadata_bytes = header_metadata_str.encode()
        header_address = f.tell()
        f.write(struct.pack('<I', len(header_metadata_bytes)))  # Write length
        f.write(header_metadata_bytes)  # Write content

        # Write file type (4 bytes) immediately after signature

        # Initialize a dictionary to store addresses
        addresses = {}

        # Write content blocks and record their addresses

        # Write cover content if exists
        cover_content = notebook.get_cover().get_content()
        if cover_content is not None:
            addresses['COVER_1'] = f.tell()
            f.write(struct.pack('<I', len(cover_content)))  # Write length (4 bytes)
            f.write(cover_content)  # Write content

        # Write keyword content
        for i, keyword in enumerate(notebook.get_keywords()):
            content = keyword.get_content()
            if content is not None:
                key = f'KEYWORD_{i:08d}'
                addresses[key] = f.tell()
                f.write(struct.pack('<I', len(content)))  # Write length
                f.write(content)  # Write content

        # Write title content
        for i, title in enumerate(notebook.get_titles()):
            content = title.get_content()
            if content is not None:
                key = f'TITLE_{i:08d}'
                addresses[key] = f.tell()
                f.write(struct.pack('<I', len(content)))  # Write length
                f.write(content)  # Write content

        # Write link content
        for i, link in enumerate(notebook.get_links()):
            content = link.get_content()
            if content is not None:
                key = f'LINK{i:08d}'
                addresses[key] = f.tell()
                f.write(struct.pack('<I', len(content)))  # Write length
                f.write(content)  # Write content

        # Write page content
        page_addresses = []
        for i, page in enumerate(notebook.pages):
            # Store page address
            page_addresses.append(f.tell())

            # Create page metadata
            page_metadata = {}
            for key, value in page.metadata.items():
                if key != '__layers__':  # Skip layers, we'll handle them separately
                    page_metadata[key] = value

            # If page has layers, write layer content and update metadata
            if page.is_layer_supported():
                layer_addresses = []
                for layer in page.get_layers():
                    content = layer.get_content()
                    if content is not None:
                        # Store layer address
                        layer_addresses.append(f.tell())
                        f.write(struct.pack('<I', len(content)))  # Write length
                        f.write(content)  # Write content
                    else:
                        layer_addresses.append(0)  # No content

                # Update page metadata with layer addresses
                for i, addr in enumerate(layer_addresses):
                    layer_name = page.get_layers()[i].get_name()
                    if layer_name:
                        page_metadata[layer_name] = str(addr)

                for layer in page.get_layers():
                    layer_md = layer.metadata
                    if layer_md:
                        layer_metadata_str = ''.join([f'<{k}:{v}>' for k, v in layer_md.items() if k not in exclude_fields])
                        layer_md_bytes = layer_metadata_str.encode()
                        f.write(struct.pack('<I', len(layer_md_bytes)))  # Write length
                        f.write(layer_md_bytes)  # Write content
            else:
                # Write page content directly
                content = page.get_content()
                if content is not None:
                    content_address = f.tell()
                    f.write(struct.pack('<I', len(content)))  # Write length
                    f.write(content)  # Write content
                    page_metadata['DATA'] = str(content_address)

            # Write totalpath if exists
            totalpath = page.get_totalpath()
            if totalpath is not None:
                totalpath_address = f.tell()
                f.write(struct.pack('<I', len(totalpath)))  # Write length
                f.write(totalpath)  # Write content
                page_metadata['TOTALPATH'] = str(totalpath_address)

            # Write recogn_file if exists
            recogn_file = page.get_recogn_file()
            if recogn_file is not None:
                recogn_file_address = f.tell()
                f.write(struct.pack('<I', len(recogn_file)))  # Write length
                f.write(recogn_file)  # Write content
                page_metadata['RECOGNFILE'] = str(recogn_file_address)

            # Write recogn_text if exists
            recogn_text = page.get_recogn_text()
            if recogn_text is not None:
                recogn_text_address = f.tell()
                f.write(struct.pack('<I', len(recogn_text)))  # Write length
                f.write(recogn_text)  # Write content
                page_metadata['RECOGNTEXT'] = str(recogn_text_address)

            # Write page metadata
            page_metadata_str = ''.join([f'<{k}:{v}>' for k, v in page_metadata.items()])
            page_metadata_bytes = page_metadata_str.encode()
            page_metadata_address = f.tell()
            f.write(struct.pack('<I', len(page_metadata_bytes)))  # Write length
            f.write(page_metadata_bytes)  # Write content

            # Update page address to point to metadata
            page_addresses[-1] = page_metadata_address


        # Create footer metadata
        footer_metadata = {}
        for key, value in notebook.get_metadata().footer.items():
            if key not in ['__keywords__', '__titles__', '__links__']:  # Skip these, we'll handle them separately
                footer_metadata[key] = value

        # Update footer with addresses
        footer_metadata.update(addresses)

        # Add page addresses to footer
        if notebook.get_signature().startswith('SN_FILE_ASA'):
            # Original Supernote
            if len(page_addresses) == 1:
                footer_metadata['PAGE'] = str(page_addresses[0])
            else:
                footer_metadata['PAGE'] = [str(addr) for addr in page_addresses]
        else:
            # Supernote X-series
            for i, addr in enumerate(page_addresses):
                footer_metadata[f'PAGE{i:08d}'] = str(addr)

        # Add header address to footer
        footer_metadata['FILE_FEATURE'] = str(header_address)

        # Write footer metadata
        footer_metadata_str = ''.join([f'<{k}:{v}>' for k, v in footer_metadata.items()])
        footer_metadata_bytes = footer_metadata_str.encode()
        footer_address = f.tell()
        f.write(struct.pack('<I', len(footer_metadata_bytes)))  # Write length
        f.write(footer_metadata_bytes)  # Write content

        # Write footer address at the end of the file
        f.write(struct.pack('<I', footer_address))

    return None