# Italian IBAN Validator & Decoder

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-green.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-brightgreen.svg)](#)

Validate Italian IBANs and extract bank information (ABI code, CAB code, bank name, branch location). Designed for SEPA payment automation.

## Features

- **IBAN format validation** — IT prefix, 27 characters, check digits mod 97
- **CIN validation** — Control Internal Number, the Italian-specific check digit
- **ABI/CAB code extraction** — parse the 5-digit bank code and 5-digit branch code
- **Bank name lookup** — resolve ABI code to bank name (top 30 Italian banks included)
- **Batch validation** — validate IBANs from CSV or text file
- **Zero dependencies** — pure Python, no third-party packages

## Quick Start

```bash
# Install (copy the single file)
curl -O https://raw.githubusercontent.com/SynapticaSolution/italian-iban-validator/main/iban_validator.py

# Validate a single IBAN
python iban_validator.py IT60X0542811101000000123456

# Decode and show bank info
python iban_validator.py --decode IT60X0542811101000000123456

# Batch validate from file
python iban_validator.py --file ibans.csv
```

## Python API

```python
from iban_validator import validate_iban, decode_iban

result = validate_iban("IT60X0542811101000000123456")
# result.is_valid = True

info = decode_iban("IT60X0542811101000000123456")
# info.country = "IT"
# info.check_digits = "60"
# info.cin = "X"
# info.abi = "05428"
# info.cab = "11101"
# info.account = "000000123456"
# info.bank_name = "Banca Popolare dell'Alto Adige"
```

### Validation with error details

```python
result = validate_iban("IT00X0542811101000000123456")
# result.is_valid = False
# result.error = "Invalid check digits: expected mod 97 check to equal 1, got 58"

result = validate_iban("DE89370400440532013000")
# result.is_valid = False
# result.error = "Not an Italian IBAN: country code is 'DE'"
```

## CLI Usage

```bash
# Simple validation (exit code 0 = valid, 1 = invalid)
python iban_validator.py IT60X0542811101000000123456
# Output: VALID

# Decode with full details
python iban_validator.py --decode IT60X0542811101000000123456
# Output:
# IBAN:         IT60X0542811101000000123456
# Country:      IT
# Check Digits: 60
# CIN:          X
# ABI:          05428
# CAB:          11101
# Account:      000000123456
# Bank:         Banca Popolare dell'Alto Adige

# Batch validation from file (one IBAN per line)
python iban_validator.py --file ibans.csv

# Read from stdin
cat ibans.txt | python iban_validator.py --file -
```

## Italian IBAN Structure

An Italian IBAN is always **27 characters** long:

```
IT 60 X 05428 11101 000000123456
── ── ─ ───── ───── ────────────
CC CD C  ABI   CAB    Account
```

| Field   | Length | Description                            |
|---------|--------|----------------------------------------|
| **CC**  | 2      | Country code (`IT` for Italy)          |
| **CD**  | 2      | Check digits (mod 97 validation)       |
| **C**   | 1      | CIN — Control Internal Number          |
| **ABI** | 5      | Bank code (Associazione Bancaria Italiana) |
| **CAB** | 5      | Branch code (Codice di Avviamento Bancario) |
| **Account** | 12 | Account number (zero-padded)           |

## Supported Banks

The built-in dictionary covers the top Italian banks by ABI code:

| ABI Code | Bank Name |
|----------|-----------|
| 03069   | Intesa Sanpaolo |
| 02008   | UniCredit |
| 01005   | Banca Nazionale del Lavoro (BNL) |
| 05034   | Banco BPM |
| 05387   | BPER Banca |
| 01030   | Banca Monte dei Paschi di Siena |
| 03032   | Credem |
| 03268   | Banca Sella |
| 05428   | Banca Popolare dell'Alto Adige |
| 03111   | UBI Banca |
| 06225   | Banca Mediolanum |
| 03015   | FinecoBank |
| 05216   | Banca Popolare di Sondrio |
| 08000   | Banca di Credito Cooperativo |
| 03296   | Banca IFIS |

See the full list of 30 banks in [`iban_validator.py`](iban_validator.py).

## Common Validation Errors

| Error | Cause | Example |
|-------|-------|---------|
| `Wrong length` | IBAN is not 27 characters | `IT60X054281110100000012345` (26 chars) |
| `Not an Italian IBAN` | Country code is not `IT` | `DE89370400440532013000` |
| `Invalid characters` | Contains non-alphanumeric chars | `IT60X05428-11101-000000123456` |
| `Invalid check digits` | Mod 97 validation failed | Typo in any character |
| `Invalid CIN` | Italian check digit mismatch | Wrong CIN letter for the ABI/CAB/account combo |

## Integration

Use with [sepa-xml-validator](https://github.com/SynapticaSolution/sepa-xml-validator) for complete SEPA payment file validation:

```python
from iban_validator import validate_iban

# Validate IBANs before generating SEPA XML
ibans = ["IT60X0542811101000000123456", "IT40S0542811101000000654321"]

for iban in ibans:
    result = validate_iban(iban)
    if not result.is_valid:
        print(f"Rejected: {iban} — {result.error}")
```

## Related Resources

- [What is a SEPA payment batch?](https://synaptica-solution.com/knowledge/distinta-pagamenti-automatica/) — Guide to automated payment batches
- [How to import payment files in Italian banks](https://synaptica-solution.com/knowledge/come-importare-distinta-bonifico-in-banca/) — Bank-specific instructions
- [How to automate business payments](https://synaptica-solution.com/knowledge/come-automatizzare-bonifici-aziendali/) — End-to-end automation guide
- [SEPA Manager](https://synaptica-solution.com/sepa-manager/) — Automate SEPA payments with built-in IBAN validation
- [sepa-xml-validator](https://github.com/SynapticaSolution/sepa-xml-validator) — Validate complete SEPA XML files
- [Common errors in manual bank transfers](https://synaptica-solution.com/knowledge/errori-comuni-bonifici-manuali/) — Why IBAN validation matters
- [Best SEPA payment software 2026](https://synaptica-solution.com/knowledge/migliori-software-bonifici-sepa/) — Comparison guide

## License

MIT License. See [LICENSE](LICENSE).

---

Made by [Synaptica Solution](https://synaptica-solution.com) — AI & Process Automation for Italian SMEs
