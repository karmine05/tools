# Fleet Software Finder

A Python tool to query the Fleet API and find all hosts with specified software installed across your Fleet instance.

**Authors:**
- Original Bash Script: Dhruv Majumdar (karmine@tutanota.com)
- Python Conversion & Enhancements: [Austin Parker](https://github.com/8bitaustin) (austin@packet415.com)

## Features

- 🔍 **Search for any software** across your Fleet instance
- 🚀 **Parallel API requests** for fast processing (10x+ faster than sequential)
- 🎯 **Flexible filtering** with inclusion/exclusion patterns
- 📦 **Source filtering** (programs, extensions, packages, etc.)
- 👥 **Multi-team support** - search single team or all teams at once
- 🤖 **Headless mode** for automation and scripting
- 📊 **Multiple output formats** (JSON, JSONL, CSV, human-readable text)
- ⚡ **Interactive or command-line** operation modes

## Requirements

- Python 3.7+
- `requests` library
- Fleet API access with valid token

## Installation

1. Clone or download this repository:
```bash
git clone <repository-url>
cd fleetdm/javaFinder
```

2. Install dependencies:
```bash
pip install requests
```

Or using the requirements file:
```bash
pip install -r requirements.txt
```

## Configuration

### Option 1: Environment Variables (Recommended)
```bash
export FLEET_URL="https://your-fleet-instance.com"
export FLEET_TOKEN="your-api-token-here"
```

### Option 2: Hardcode in File
Edit the `CONFIGURATION` section at the top of `software_finder.py`:
```python
HARDCODED_FLEET_URL = "https://your-fleet-instance.com"
HARDCODED_FLEET_TOKEN = "your-api-token-here"
```

**⚠️ Security Warning:** Hardcoding tokens is only recommended for personal use. Never commit API tokens to version control.

### Option 3: Command-Line Arguments
```bash
python software_finder.py \
  --fleet-url "https://your-fleet-instance.com" \
  --fleet-token "your-api-token-here" \
  --search-terms java
```

### Getting Your Fleet API Token
1. Log into your Fleet instance
2. Go to Settings → Account
3. Create or copy your API token

## Usage

### Basic Examples

```bash
# Interactive mode - search for Java
python software_finder.py --search-terms java jdk jre

# Search for Docker on specific team
python software_finder.py --fleet-id 4 --search-terms docker --output text

# Search Chrome across all teams
python software_finder.py --all-teams --search-terms chrome chromium --output csv
```

### Advanced Filtering

```bash
# Search Java but exclude Java SE versions
python software_finder.py --search-terms java --exclude-terms "java se" --output text

# Only search installed programs (exclude extensions)
python software_finder.py --search-terms python --sources programs --output text

# Exclude browser extensions from search
python software_finder.py --search-terms adblock --exclude-sources chrome_extensions firefox_addons ie_extensions

# Use regex pattern for exclusion
python software_finder.py --search-terms java --exclude-pattern "SE|Runtime Environment" --output text
```

### Automation / Headless Mode

```bash
# Headless mode (no interactive prompts)
python software_finder.py --headless --fleet-id 4 --search-terms docker --output csv

# Process all teams in headless mode
python software_finder.py --headless --all-teams --search-terms python --output json

# Increase parallel workers for faster processing
python software_finder.py --fleet-id 4 --search-terms java --max-workers 20 --output text
```

## Command-Line Options

### Required
- `--search-terms TERM [TERM ...]` - Software search terms (e.g., java jdk jre)

### Team/Fleet Selection
- `--fleet-id ID` - Specific fleet/team ID (interactive prompt if not provided)
- `--all-teams` - Process all teams (results grouped by team)

### Filtering
- `--exclude-terms TERM [TERM ...]` - Exclude software containing these terms (case-insensitive)
- `--exclude-pattern PATTERN` - Exclude using regex pattern (case-insensitive)
- `--filter-pattern PATTERN` - Advanced inclusion filter (regex)
- `--sources SOURCE [SOURCE ...]` - Only include these sources (e.g., programs apps)
- `--exclude-sources SOURCE [SOURCE ...]` - Exclude these sources

### Output
- `--output {jsonl,json,text,csv}` - Output format (default: jsonl)
- `--output-file FILENAME` - Custom output filename (default: auto-generated)

### Performance
- `--max-workers N` - Number of parallel API requests (default: 10)

### Other
- `--headless` - Run without interactive prompts (requires --fleet-id or --all-teams)
- `--fleet-url URL` - Fleet instance URL
- `--fleet-token TOKEN` - Fleet API token

## Software Sources

Fleet tracks software from various sources. Use `--sources` or `--exclude-sources` to filter:

| Source | Description |
|--------|-------------|
| `programs` | Installed applications (most common) |
| `apps` | macOS applications |
| `chrome_extensions` | Chrome browser extensions |
| `firefox_addons` | Firefox add-ons |
| `ie_extensions` | Internet Explorer extensions |
| `vscode_extensions` | VSCode extensions |
| `python_packages` | Python packages |
| `npm_packages` | NPM packages |
| `deb_packages` | Debian packages (Linux) |
| `rpm_packages` | RPM packages (Linux) |

## Output Formats

### JSONL (Default)
One JSON object per line. Easy to stream and process line-by-line.
```bash
python software_finder.py --search-terms docker --output jsonl
```

### JSON
Pretty-formatted JSON array. Good for human reading or further processing.
```bash
python software_finder.py --search-terms docker --output json
```

### Text
Human-readable report with grouping and formatting. When using `--all-teams`, results are grouped by team.
```bash
python software_finder.py --search-terms docker --output text
```

### CSV
Spreadsheet format. Includes team columns when using `--all-teams`.
```bash
python software_finder.py --search-terms docker --output csv
```

## Performance Tips

1. **Increase parallel workers** for large deployments:
   ```bash
   python software_finder.py --search-terms java --max-workers 20
   ```

2. **Filter by source** to reduce search scope:
   ```bash
   python software_finder.py --search-terms python --sources programs
   ```

3. **Use specific search terms** rather than broad terms to reduce API calls

4. **Headless mode** is faster as it skips interactive prompts

## Troubleshooting

### SSL Warning
If you see an OpenSSL/urllib3 warning, it's harmless and won't affect functionality. The script will still work correctly.

### Rate Limiting
If you experience rate limiting, reduce `--max-workers` value:
```bash
python software_finder.py --search-terms java --max-workers 5
```

### No Results Found
- Verify your search terms match actual software names in Fleet
- Check that the fleet/team has hosts with the software installed
- Try broader search terms (e.g., search "java" instead of "java 11")

## Use Cases

- **Security Audits**: Find all hosts with specific software versions
- **License Compliance**: Track commercial software installations
- **Vulnerability Management**: Identify hosts with vulnerable software versions
- **Software Inventory**: Generate comprehensive software reports
- **Cleanup Operations**: Find and decommission old software versions

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Credits

- **Original Bash Script**: Dhruv Majumdar (karmine@tutanota.com)
- **Python Port & Enhancements**: [Austin Parker](https://github.com/8bitaustin) (austin@packet415.com)

## License

[Specify your license here]

## Support

For issues or questions:
- Original author (Bash): karmine@tutanota.com
- Python version: austin@packet415.com
