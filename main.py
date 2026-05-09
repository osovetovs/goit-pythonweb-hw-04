import argparse
import asyncio
import logging

import aioshutil
from aiopath import AsyncPath


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


async def copy_file(file_path: AsyncPath, output_folder: AsyncPath) -> None:
    try:
        suffix = file_path.suffix.lower().replace(".", "")

        if not suffix:
            suffix = "no_extension"

        target_folder = output_folder / suffix
        await target_folder.mkdir(parents=True, exist_ok=True)

        target_file = target_folder / file_path.name
        await aioshutil.copyfile(file_path, target_file)

        logging.info("Copied: %s -> %s", file_path, target_file)

    except Exception as error:
        logging.error("Failed to copy file %s: %s", file_path, error)


async def collect_files(folder: AsyncPath) -> list[AsyncPath]:
    files = []

    try:
        async for item in folder.iterdir():
            if await item.is_file():
                files.append(item)
            elif await item.is_dir():
                nested_files = await collect_files(item)
                files.extend(nested_files)

    except Exception as error:
        logging.error("Failed to scan folder %s: %s", folder, error)

    return files


async def read_folder(source_folder: AsyncPath, output_folder: AsyncPath) -> None:
    try:
        files = await collect_files(source_folder)

        tasks = [
            copy_file(file_path, output_folder)
            for file_path in files
        ]

        if tasks:
            await asyncio.gather(*tasks)
        else:
            logging.info("No files found in source folder: %s", source_folder)

    except Exception as error:
        logging.error("Failed to read folder %s: %s", source_folder, error)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sort files by extension asynchronously."
    )

    parser.add_argument(
        "-s",
        "--source",
        required=True,
        help="Source folder with files to sort.",
    )

    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output folder where sorted files will be copied.",
    )

    return parser.parse_args()


async def main() -> None:
    args = parse_arguments()

    source_folder = AsyncPath(args.source)
    output_folder = AsyncPath(args.output)

    if not await source_folder.exists():
        logging.error("Source folder does not exist: %s", source_folder)
        return

    if not await source_folder.is_dir():
        logging.error("Source path is not a folder: %s", source_folder)
        return

    await output_folder.mkdir(parents=True, exist_ok=True)

    await read_folder(source_folder, output_folder)


if __name__ == "__main__":
    asyncio.run(main())