#!/usr/bin/env python3
"""Tests for the output modules CLI arguments helper."""

import sys
import unittest

try:
    import compression.zstd as compression_zstd
except ImportError:
    compression_zstd = None

from plaso.cli import tools
from plaso.cli.helpers import output_modules
from plaso.lib import errors

from tests.cli import test_lib as cli_test_lib


class OutputModulesArgumentsHelperTest(cli_test_lib.CLIToolTestCase):
    """Tests for the output modules CLI arguments helper."""

    # pylint: disable=no-member,protected-access

    _PYTHON3_13_OR_LATER = sys.version_info[0:2] >= (3, 13)

    if _PYTHON3_13_OR_LATER:
        _EXPECTED_OUTPUT = f"""\
usage: cli_helper.py [-o FORMAT] [-w OUTPUT_FILE]
                     [--compression {{zstd,gz,bz2,lzma,none}}]
                     [--compression-level COMPRESSION_LEVEL] [--fields FIELDS]

Test argument parser.

{cli_test_lib.ARGPARSE_OPTIONS:s}:
  --compression {{zstd,gz,bz2,lzma,none}}
                        Compress the output text file. Ignored for non text
                        format.zstd compression requires Python 3.14 or later.
  --compression-level, --compression_level COMPRESSION_LEVEL
                        Compression level to use, defaults to the compressor's
                        default. Ignored when used with lzma.
  --fields FIELDS       Defines which fields should be included in the output.
  -o, --output_format, --output-format FORMAT
                        The output format. Use "-o list" to see a list of
                        available output formats.
  -w, --write OUTPUT_FILE
                        Output filename.
"""

    else:
        _EXPECTED_OUTPUT = f"""\
usage: cli_helper.py [-o FORMAT] [-w OUTPUT_FILE]
                     [--compression {{zstd,gz,bz2,lzma,none}}]
                     [--compression-level COMPRESSION_LEVEL] [--fields FIELDS]

Test argument parser.

{cli_test_lib.ARGPARSE_OPTIONS:s}:
  --compression {{zstd,gz,bz2,lzma,none}}
                        Compress the output text file. Ignored for non text
                        format.zstd compression requires Python 3.14 or later.
  --compression-level COMPRESSION_LEVEL, --compression_level COMPRESSION_LEVEL
                        Compression level to use, defaults to the compressor's
                        default. Ignored when used with lzma.
  --fields FIELDS       Defines which fields should be included in the output.
  -o FORMAT, --output_format FORMAT, --output-format FORMAT
                        The output format. Use "-o list" to see a list of
                        available output formats.
  -w OUTPUT_FILE, --write OUTPUT_FILE
                        Output filename.
"""

    def testAddArguments(self):
        """Tests the AddArguments function."""
        argument_parser = self._GetTestArgumentParser("cli_helper.py")

        output_modules.OutputModulesArgumentsHelper.AddArguments(argument_parser)

        output = self._RunArgparseFormatHelp(argument_parser)
        self.assertEqual(output, self._EXPECTED_OUTPUT)

    def testParseOptions(self):
        """Tests the ParseOptions function."""
        options = cli_test_lib.TestOptions()
        options.output_format = "dynamic"
        options.write = "output.dynamic"

        test_tool = tools.CLITool()

        output_modules.OutputModulesArgumentsHelper.ParseOptions(options, test_tool)

        self.assertEqual(test_tool._output_format, options.output_format)
        self.assertEqual(test_tool._output_filename, options.write)
        self.assertEqual(test_tool._output_compression, "none")
        self.assertIsNone(test_tool._output_compression_level)

        # Test with a configuration object missing.
        with self.assertRaises(errors.BadConfigObject):
            output_modules.OutputModulesArgumentsHelper.ParseOptions(options, None)

    def testParseOptionsWithCompression(self):
        """Tests the ParseOptions function with a compression format set."""
        for compression, compression_level in (("gz", 6), ("bz2", 6), ("lzma", None)):
            options = cli_test_lib.TestOptions()
            options.output_format = "dynamic"
            options.write = "output.dynamic"
            options.compression = compression
            options.compression_level = compression_level

            test_tool = tools.CLITool()

            output_modules.OutputModulesArgumentsHelper.ParseOptions(options, test_tool)

            self.assertEqual(test_tool._output_compression, compression)
            self.assertEqual(test_tool._output_compression_level, compression_level)

    def testParseOptionsWithZstdCompression(self):
        """Tests the ParseOptions function with Zstandard compression.

        Raises:
          SkipTest: if Zstandard compression is not supported.
        """
        if compression_zstd is None:
            raise unittest.SkipTest("missing compression.zstd module")
        for compression_level in [-2, 3, 18]:
            options = cli_test_lib.TestOptions()
            options.output_format = "dynamic"
            options.write = "output.dynamic"
            options.compression = "zstd"
            options.compression_level = compression_level

            test_tool = tools.CLITool()

            output_modules.OutputModulesArgumentsHelper.ParseOptions(options, test_tool)

            self.assertEqual(test_tool._output_compression, "zstd")
            self.assertEqual(test_tool._output_compression_level, compression_level)

    def testParseOptionsWithZstdCompressionUnavailable(self):
        """Tests ParseOptions with Zstandard compression unavailable."""
        options = cli_test_lib.TestOptions()
        options.output_format = "dynamic"
        options.write = "output.dynamic"
        options.compression = "zstd"
        options.compression_level = 3

        test_tool = tools.CLITool()

        original_compression_zstd = output_modules.compression_zstd
        output_modules.compression_zstd = None

        try:
            with self.assertRaises(errors.BadConfigOption):
                output_modules.OutputModulesArgumentsHelper.ParseOptions(
                    options, test_tool
                )
        finally:
            output_modules.compression_zstd = original_compression_zstd

    def testParseOptionsWithInvalidCompressionLevel(self):
        """Tests the ParseOptions function with an invalid compression level."""
        for compression, compression_level in (
            ("gz", 0),
            ("gz", 10),
            ("gz", -1),
            ("bz2", 0),
            ("bz2", 10),
        ):
            options = cli_test_lib.TestOptions()
            options.output_format = "dynamic"
            options.write = "output.dynamic"
            options.compression = compression
            options.compression_level = compression_level

            test_tool = tools.CLITool()

            with self.assertRaises(errors.BadConfigOption):
                output_modules.OutputModulesArgumentsHelper.ParseOptions(
                    options, test_tool
                )

    def testParseOptionsWithInvalidZstdCompressionLevel(self):
        """Tests ParseOptions with an invalid Zstandard compression level.

        Raises:
          SkipTest: if Zstandard compression is not supported.
        """
        if compression_zstd is None:
            raise unittest.SkipTest("missing compression.zstd module")

        options = cli_test_lib.TestOptions()
        options.output_format = "dynamic"
        options.write = "output.dynamic"
        options.compression = "zstd"
        options.compression_level = 999

        test_tool = tools.CLITool()

        with self.assertRaises(errors.BadConfigOption):
            output_modules.OutputModulesArgumentsHelper.ParseOptions(options, test_tool)


if __name__ == "__main__":
    unittest.main()
