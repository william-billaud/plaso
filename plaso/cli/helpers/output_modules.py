"""The output modules CLI arguments helper."""

import sys

from plaso.cli import tools
from plaso.cli.helpers import interface
from plaso.cli.helpers import manager
from plaso.lib import errors
from plaso.output import manager as output_manager

try:
    import compression.zstd as compression_zstd
except ImportError:
    compression_zstd = None


class OutputModulesArgumentsHelper(interface.ArgumentsHelper):
    """Output modules CLI arguments helper."""

    NAME = "output_modules"
    DESCRIPTION = "Output modules command line arguments."

    @classmethod
    def AddArguments(cls, argument_group):
        """Adds command line arguments to an argument group.

        This function takes an argument parser or an argument group object and adds to
        it all the command line arguments this helper supports.

        Args:
          argument_group (argparse._ArgumentGroup|argparse.ArgumentParser): argparse
              group.
        """
        argument_group.add_argument(
            "-o",
            "--output_format",
            "--output-format",
            metavar="FORMAT",
            dest="output_format",
            default="dynamic",
            help=(
                'The output format. Use "-o list" to see a list of available output '
                "formats."
            ),
        )
        argument_group.add_argument(
            "-w",
            "--write",
            metavar="OUTPUT_FILE",
            dest="write",
            help="Output filename.",
        )
        argument_group.add_argument(
            "--compression",
            choices=["zstd", "gz", "bz2", "lzma", "none"],
            dest="compression",
            default="none",
            help=(
                "Compress the output text file. Ignored for non text format."
                "zstd compression requires "
                "Python 3.14 or later."
            ),
        )
        argument_group.add_argument(
            "--compression-level",
            "--compression_level",
            type=int,
            dest="compression_level",
            default=None,
            help="Compression level to use, defaults to the compressor's default."
            " Ignored when used with lzma.",
        )
        # TODO: determine if this is repeated elsewhere and refactor this into
        # a helper function.
        arguments = sys.argv[1:]
        output_format = "dynamic"

        for argument_index, argument in enumerate(arguments):
            if argument in ("-o", "--output_format", "--output-format"):
                if argument_index + 1 < len(arguments):
                    output_format = arguments[argument_index + 1].strip()
                break
            if argument.startswith(("--output_format=", "--output-format=")):
                output_format = argument.split("=", 1)[1].strip()
                break
            if argument.startswith("-o") and len(argument) > 2:
                output_format = argument[2:].strip()
                break

        # Only add the arguments of a single supported output format, an
        # unsupported output format is reported by ParseOptions.
        if output_manager.OutputManager.HasOutputClass(output_format):
            manager.ArgumentHelperManager.AddCommandLineArguments(
                argument_group, category="output", names=[output_format.lower()]
            )

    @classmethod
    def ParseOptions(cls, options, configuration_object):
        """Parses and validates options.

        Args:
          options (argparse.Namespace): parser options.
          configuration_object (CLITool): object to be configured by the argument
              helper.

        Raises:
          BadConfigObject: when the configuration object is of the wrong type.
          BadConfigOption: when the output format is not supported or the output is not
              provided or already exists.
        """
        if not isinstance(configuration_object, tools.CLITool):
            raise errors.BadConfigObject(
                "Configuration object is not an instance of CLITool"
            )

        output_format = getattr(options, "output_format", "dynamic")
        output_filename = getattr(options, "write", None)
        output_compression = getattr(options, "compression", "none")
        output_compression_level = getattr(options, "compression_level", None)

        if output_format != "list":
            if not output_manager.OutputManager.HasOutputClass(output_format):
                raise errors.BadConfigOption(
                    f"Unsupported output format: {output_format:s}."
                )

        if output_compression == "zstd":
            if compression_zstd is None:
                raise errors.BadConfigOption(
                    "Zstandard compression requires Python 3.14 or later."
                )
        if not cls._CheckValidCompressionLevel(
            output_compression, output_compression_level
        ):
            raise errors.BadConfigOption(
                f"Invalid compression level for output format: "
                f"{output_compression:s} : {output_compression_level:d}."
            )
        setattr(configuration_object, "_output_format", output_format)
        setattr(configuration_object, "_output_filename", output_filename)
        setattr(configuration_object, "_output_compression", output_compression)
        setattr(
            configuration_object,
            "_output_compression_level",
            output_compression_level,
        )

    @classmethod
    def _CheckValidCompressionLevel(cls, compression_algorithm, compression_level):
        """Checks if the compression level is valid for the given algorithm.

        Args:
          compression_algorithm (Optional[str]): compression algorithm
            (zstd, bz2, gz, lzma or None).
          compression_level (Optional[int]): compression level to use.
              helper.
        Returns:
          bool: true if compression level is valid, false otherwise.
        """
        if compression_algorithm is None:
            return True
        if compression_algorithm == "zstd":
            lower, upper = (
                compression_zstd.CompressionParameter.compression_level.bounds()
            )
            return lower <= compression_level <= upper
        if compression_algorithm in ["gz", "bz2"]:
            return 1 <= compression_level <= 9
        return True


manager.ArgumentHelperManager.RegisterHelper(OutputModulesArgumentsHelper)
