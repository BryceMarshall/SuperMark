import argparse

from supernotelib import load_notebook

from src.conversion import MarginGridNotebook


def subcommand_convert(args):

    converter = MarginGridNotebook(load_notebook(args.input))
    output = converter.process_pages()
    print(str(output))

    # merge_md(str(output), Path(event.dest_path))

def main():
    parser = argparse.ArgumentParser(prog='supermark', description="Processes note files to Markdown")
    subparsers = parser.add_subparsers()

    parser_convert = subparsers.add_parser("convert")
    parser_convert.add_argument("input", help="Input file")
    parser_convert.set_defaults(handler=subcommand_convert)

    args = parser.parse_args()
    if hasattr(args, 'handler'):
        args.handler(args)

if __name__ == "__main__":
    main()