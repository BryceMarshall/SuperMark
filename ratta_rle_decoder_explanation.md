# RattaRleDecoder Explanation

## Overview
The `RattaRleDecoder` class in the `supernotelib.decoder` module is responsible for decoding compressed bitmap data from Supernote devices using the RATTA_RLE protocol. RLE stands for Run-Length Encoding, which is a form of lossless data compression where runs of data (sequences with the same value) are stored as a single data value and count.

## Data Format
The data processed by the `RattaRleDecoder` is in a custom Run-Length Encoding format specific to Ratta Supernote devices. The format consists of pairs of bytes:

1. The first byte is a color code that represents the pixel color
2. The second byte is a length value that indicates how many consecutive pixels have that color

The format uses special color codes to represent different colors:
- `0x61`: Black
- `0x62`: Background (transparent)
- `0x63`: Dark Gray
- `0x64`: Gray
- `0x65`: White
- `0x66`: Marker Black
- `0x67`: Marker Dark Gray
- `0x68`: Marker Gray

## Decoding Process
The decoding process in `RattaRleDecoder` works as follows:

1. **Initialization**: The decoder sets up the appropriate color palette and determines the bit depth (8 bits for grayscale, 24 bits for RGB).

2. **Iterative Decoding**: The decoder iterates through the compressed data in pairs of bytes:
   - The first byte is the color code
   - The second byte is the length value

3. **Length Interpretation**: The length value is interpreted in different ways:
   - If the length is `0xFF` (255), it's a special marker indicating a large run length (either `0x4000` or `0x400` for blank pages)
   - If the high bit of length is set (length & 0x80 != 0), it's part of a two-byte length encoding
   - Otherwise, the length is incremented by 1 and used directly

4. **Two-byte Length Handling**: For longer runs, the decoder uses a two-byte encoding:
   - If the current color code matches the previous held color code, the lengths are combined
   - The formula used is: `length = 1 + length + (((prev_length & 0x7f) + 1) << 7)`
   - This allows encoding much longer runs efficiently

5. **Color Expansion**: For each color code and length pair, the decoder creates a byte array of the appropriate color repeated for the specified length

6. **Final Assembly**: All the expanded color runs are concatenated to form the complete uncompressed bitmap

7. **Validation**: The decoder checks if the uncompressed data length matches the expected length based on the page dimensions and bit depth

## Example
For example, if the compressed data contains the bytes `[0x61, 0x05, 0x62, 0x0A]`, this would be decoded as:
- 6 black pixels (color code 0x61, length 0x05 + 1)
- 11 transparent pixels (color code 0x62, length 0x0A + 1)

For longer runs, the encoding is more complex. If we have `[0x61, 0x82, 0x61, 0x03]`, this would be decoded as:
- 387 black pixels (using the two-byte length encoding formula)

## Special Cases
- **Tail Length Adjustment**: The decoder has special handling for the last run to ensure the total bitmap size is correct
- **Horizontal Pages**: The decoder can handle both vertical and horizontal page orientations by swapping width and height
- **All Blank Pages**: Special handling for blank pages with a different special length value

This decoding scheme allows for efficient compression of Supernote's bitmap data, particularly for the e-ink displays where there are often large areas of the same color.