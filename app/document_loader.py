from pathlib import Path


def load_txt(file_path: str) -> str:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    if not path.is_file():
        raise ValueError(
            f"Path is not a file: {file_path}"
        )

    if path.suffix.lower() != ".txt":
        raise ValueError(
            "Only TXT files are supported"
        )

    try:
        return path.read_text(encoding="utf-8-sig")

    except UnicodeDecodeError as e:
        raise ValueError(
            "Unable to decode TXT file. UTF-8 encoding is required."
        ) from e