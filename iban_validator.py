#!/usr/bin/env python3
"""
Italian IBAN Validator & Decoder

Validate Italian IBANs and extract bank information (ABI, CAB, bank name).
Zero dependencies, pure Python.

Usage:
    python iban_validator.py IT60X0542811101000000123456
    python iban_validator.py --decode IT60X0542811101000000123456
    python iban_validator.py --file ibans.csv

API:
    from iban_validator import validate_iban, decode_iban

License: MIT
Author: Synaptica Solution (https://synaptica-solution.com)
"""

import sys
import argparse
from dataclasses import dataclass
from typing import Optional

# ---------------------------------------------------------------------------
# ABI -> Bank name dictionary (top 30 Italian banks)
# ---------------------------------------------------------------------------

ABI_BANK_MAP = {
    "01005": "Banca Nazionale del Lavoro (BNL)",
    "01030": "Banca Monte dei Paschi di Siena",
    "02008": "UniCredit",
    "03002": "Banca Generali",
    "03015": "FinecoBank",
    "03032": "Credem",
    "03069": "Intesa Sanpaolo",
    "03111": "UBI Banca",
    "03226": "Banco Desio",
    "03239": "Banca Passadore",
    "03268": "Banca Sella",
    "03296": "Banca IFIS",
    "03311": "CheBanca!",
    "03332": "Banca Profilo",
    "03440": "Banca Sistema",
    "05018": "Banco di Sardegna",
    "05034": "Banco BPM",
    "05216": "Banca Popolare di Sondrio",
    "05387": "BPER Banca",
    "05390": "Banca Popolare di Bari",
    "05428": "Banca Popolare dell'Alto Adige",
    "05584": "Banca Popolare di Puglia e Basilicata",
    "05696": "Banca Popolare del Lazio",
    "05704": "Banca Popolare di Cividale",
    "05856": "Banca Valsabbina",
    "06225": "Banca Mediolanum",
    "06230": "Banca Widiba",
    "08000": "Banca di Credito Cooperativo",
    "03075": "Banca Aletti",
    "03127": "Banca Carige",
}


# ---------------------------------------------------------------------------
# CIN computation tables (Italian-specific check digit)
# ---------------------------------------------------------------------------

_CIN_ODD = {
    "0": 1,
    "1": 0,
    "2": 5,
    "3": 7,
    "4": 9,
    "5": 13,
    "6": 15,
    "7": 17,
    "8": 19,
    "9": 21,
    "A": 1,
    "B": 0,
    "C": 5,
    "D": 7,
    "E": 9,
    "F": 13,
    "G": 15,
    "H": 17,
    "I": 19,
    "J": 21,
    "K": 2,
    "L": 4,
    "M": 18,
    "N": 20,
    "O": 11,
    "P": 3,
    "Q": 6,
    "R": 8,
    "S": 12,
    "T": 14,
    "U": 16,
    "V": 10,
    "W": 22,
    "X": 25,
    "Y": 24,
    "Z": 23,
}

_CIN_EVEN = {
    "0": 0,
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "A": 0,
    "B": 1,
    "C": 2,
    "D": 3,
    "E": 4,
    "F": 5,
    "G": 6,
    "H": 7,
    "I": 8,
    "J": 9,
    "K": 10,
    "L": 11,
    "M": 12,
    "N": 13,
    "O": 14,
    "P": 15,
    "Q": 16,
    "R": 17,
    "S": 18,
    "T": 19,
    "U": 20,
    "V": 21,
    "W": 22,
    "X": 23,
    "Y": 24,
    "Z": 25,
}

_CIN_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _compute_cin(abi: str, cab: str, account: str) -> str:
    """Compute the CIN character for the given ABI, CAB, and account number."""
    code = abi + cab + account  # 22 characters
    total = 0
    for i, ch in enumerate(code):
        # positions are 1-based: odd positions use _CIN_ODD, even use _CIN_EVEN
        if (i + 1) % 2 == 1:  # odd position
            total += _CIN_ODD[ch.upper()]
        else:  # even position
            total += _CIN_EVEN[ch.upper()]
    return _CIN_LETTERS[total % 26]


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class ValidationResult:
    """Result of IBAN validation."""

    is_valid: bool
    error: Optional[str] = None
    iban: Optional[str] = None


@dataclass
class IBANInfo:
    """Decoded Italian IBAN information."""

    iban: str
    country: str
    check_digits: str
    cin: str
    abi: str
    cab: str
    account: str
    bank_name: Optional[str] = None
    is_valid: bool = True
    error: Optional[str] = None


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------


def _normalize_iban(iban: str) -> str:
    """Remove spaces, dashes, and convert to uppercase."""
    return iban.replace(" ", "").replace("-", "").replace(".", "").upper()


def _mod97_check(iban: str) -> int:
    """
    Compute the mod 97 remainder for IBAN validation (ISO 13616).
    Move the first 4 chars to the end, convert letters to numbers (A=10..Z=35),
    then compute mod 97.
    """
    rearranged = iban[4:] + iban[:4]
    numeric_str = ""
    for ch in rearranged:
        if ch.isdigit():
            numeric_str += ch
        else:
            numeric_str += str(ord(ch) - ord("A") + 10)
    return int(numeric_str) % 97


def validate_iban(iban: str) -> ValidationResult:
    """
    Validate an Italian IBAN.

    Checks:
    1. Format: IT prefix, 27 characters, alphanumeric
    2. Check digits: mod 97 == 1
    3. CIN: Italian-specific check character

    Args:
        iban: The IBAN string to validate.

    Returns:
        ValidationResult with is_valid and optional error message.
    """
    normalized = _normalize_iban(iban)

    # Check length
    if len(normalized) != 27:
        return ValidationResult(
            is_valid=False,
            error=f"Wrong length: expected 27 characters, got {len(normalized)}",
            iban=normalized,
        )

    # Check country code
    if not normalized.startswith("IT"):
        return ValidationResult(
            is_valid=False,
            error=f"Not an Italian IBAN: country code is '{normalized[:2]}'",
            iban=normalized,
        )

    # Check alphanumeric
    if not normalized.isalnum():
        return ValidationResult(
            is_valid=False,
            error="Invalid characters: IBAN must contain only letters and digits",
            iban=normalized,
        )

    # Check digits must be numeric
    check_digits = normalized[2:4]
    if not check_digits.isdigit():
        return ValidationResult(
            is_valid=False,
            error=f"Check digits must be numeric, got '{check_digits}'",
            iban=normalized,
        )

    # CIN must be a letter
    cin = normalized[4]
    if not cin.isalpha():
        return ValidationResult(
            is_valid=False,
            error=f"CIN must be a letter, got '{cin}'",
            iban=normalized,
        )

    # ABI and CAB must be numeric
    abi = normalized[5:10]
    cab = normalized[10:15]
    account = normalized[15:27]

    if not abi.isdigit():
        return ValidationResult(
            is_valid=False,
            error=f"ABI code must be numeric, got '{abi}'",
            iban=normalized,
        )

    if not cab.isdigit():
        return ValidationResult(
            is_valid=False,
            error=f"CAB code must be numeric, got '{cab}'",
            iban=normalized,
        )

    if not account.isdigit():
        return ValidationResult(
            is_valid=False,
            error=f"Account number must be numeric, got '{account}'",
            iban=normalized,
        )

    # Mod 97 check
    remainder = _mod97_check(normalized)
    if remainder != 1:
        return ValidationResult(
            is_valid=False,
            error=f"Invalid check digits: expected mod 97 check to equal 1, got {remainder}",
            iban=normalized,
        )

    # CIN validation
    expected_cin = _compute_cin(abi, cab, account)
    if cin != expected_cin:
        return ValidationResult(
            is_valid=False,
            error=f"Invalid CIN: expected '{expected_cin}', got '{cin}'",
            iban=normalized,
        )

    return ValidationResult(is_valid=True, iban=normalized)


def decode_iban(iban: str) -> IBANInfo:
    """
    Decode an Italian IBAN into its components.

    Extracts country code, check digits, CIN, ABI, CAB, account number,
    and looks up the bank name from the ABI code.

    Args:
        iban: The IBAN string to decode.

    Returns:
        IBANInfo with all decoded fields.
    """
    normalized = _normalize_iban(iban)

    # Validate first
    result = validate_iban(normalized)
    if not result.is_valid:
        return IBANInfo(
            iban=normalized,
            country=normalized[:2] if len(normalized) >= 2 else "",
            check_digits=normalized[2:4] if len(normalized) >= 4 else "",
            cin=normalized[4] if len(normalized) >= 5 else "",
            abi=normalized[5:10] if len(normalized) >= 10 else "",
            cab=normalized[10:15] if len(normalized) >= 15 else "",
            account=normalized[15:27] if len(normalized) >= 27 else "",
            is_valid=False,
            error=result.error,
        )

    abi = normalized[5:10]
    bank_name = ABI_BANK_MAP.get(abi)

    return IBANInfo(
        iban=normalized,
        country=normalized[:2],
        check_digits=normalized[2:4],
        cin=normalized[4],
        abi=abi,
        cab=normalized[10:15],
        account=normalized[15:27],
        bank_name=bank_name,
        is_valid=True,
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_decode(info: IBANInfo) -> None:
    """Pretty-print decoded IBAN info."""
    print(f"IBAN:         {info.iban}")
    print(f"Country:      {info.country}")
    print(f"Check Digits: {info.check_digits}")
    print(f"CIN:          {info.cin}")
    print(f"ABI:          {info.abi}")
    print(f"CAB:          {info.cab}")
    print(f"Account:      {info.account}")
    if info.bank_name:
        print(f"Bank:         {info.bank_name}")
    else:
        print("Bank:         (unknown ABI code)")
    if not info.is_valid:
        print(f"Status:       INVALID — {info.error}")
    else:
        print("Status:       VALID")


def _process_file(filepath: str, decode: bool) -> int:
    """Process a file with one IBAN per line. Returns count of invalid IBANs."""
    invalid_count = 0
    source = sys.stdin if filepath == "-" else open(filepath, "r")

    try:
        for line_num, line in enumerate(source, 1):
            iban = line.strip()
            if not iban or iban.startswith("#"):
                continue

            # Handle CSV: take first column
            if "," in iban:
                iban = iban.split(",")[0].strip()
            if ";" in iban:
                iban = iban.split(";")[0].strip()

            if decode:
                info = decode_iban(iban)
                print(f"--- Line {line_num} ---")
                _print_decode(info)
                print()
                if not info.is_valid:
                    invalid_count += 1
            else:
                result = validate_iban(iban)
                status = "VALID" if result.is_valid else f"INVALID ({result.error})"
                print(f"Line {line_num}: {result.iban} — {status}")
                if not result.is_valid:
                    invalid_count += 1
    finally:
        if source is not sys.stdin:
            source.close()

    return invalid_count


def main():
    parser = argparse.ArgumentParser(
        description="Validate and decode Italian IBANs.",
        epilog="Made by Synaptica Solution (https://synaptica-solution.com)",
    )
    parser.add_argument(
        "iban",
        nargs="?",
        help="Italian IBAN to validate",
    )
    parser.add_argument(
        "--decode",
        "-d",
        action="store_true",
        help="Decode IBAN and show bank information",
    )
    parser.add_argument(
        "--file",
        "-f",
        metavar="PATH",
        help="Validate IBANs from file (one per line, use - for stdin)",
    )

    args = parser.parse_args()

    if args.file:
        invalid = _process_file(args.file, args.decode)
        if invalid > 0:
            print(f"\n{invalid} invalid IBAN(s) found.")
            sys.exit(1)
        else:
            print("\nAll IBANs valid.")
            sys.exit(0)

    if not args.iban:
        parser.print_help()
        sys.exit(2)

    if args.decode:
        info = decode_iban(args.iban)
        _print_decode(info)
        sys.exit(0 if info.is_valid else 1)
    else:
        result = validate_iban(args.iban)
        if result.is_valid:
            print("VALID")
            sys.exit(0)
        else:
            print(f"INVALID: {result.error}")
            sys.exit(1)


if __name__ == "__main__":
    main()
