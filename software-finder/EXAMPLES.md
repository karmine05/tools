# Fleet Software Finder - Usage Examples

This document provides real-world examples for using the Fleet Software Finder.

## Table of Contents
- [Basic Searches](#basic-searches)
- [Filtering Examples](#filtering-examples)
- [Source-Based Filtering](#source-based-filtering)
- [Multi-Team Operations](#multi-team-operations)
- [Automation Examples](#automation-examples)
- [Performance Optimization](#performance-optimization)

## Basic Searches

### Find all Java installations
```bash
python software_finder.py --search-terms java jdk jre --output text
```

### Find Docker on a specific team
```bash
python software_finder.py --fleet-id 4 --search-terms docker --output csv
```

### Find Google Chrome installations
```bash
python software_finder.py --search-terms chrome chromium "google chrome" --output text
```

### Find Python installations
```bash
python software_finder.py --search-terms python python3 --output json
```

## Filtering Examples

### Exclude specific versions
```bash
# Find Java but exclude Java SE
python software_finder.py --search-terms java --exclude-terms "java se" javase --output text

# Find Python but exclude Python 2.x
python software_finder.py --search-terms python --exclude-pattern "python\s*2\." --output text
```

### Complex exclusions with regex
```bash
# Find Java but exclude Runtime Environments and SE versions
python software_finder.py --search-terms java --exclude-pattern "SE|Runtime Environment|JRE" --output text

# Find browsers but exclude beta/dev versions
python software_finder.py --search-terms chrome firefox --exclude-pattern "beta|dev|canary" --output csv
```

### Combine multiple filters
```bash
# Find Java programs only (no extensions), exclude SE versions
python software_finder.py \
  --search-terms java jdk jre \
  --exclude-terms "java se" \
  --sources programs \
  --output text
```

## Source-Based Filtering

### Only search installed applications
```bash
# Programs only - most common use case
python software_finder.py --search-terms slack --sources programs --output text

# macOS apps only
python software_finder.py --search-terms docker --sources apps --output text
```

### Search browser extensions only
```bash
# Chrome extensions
python software_finder.py --search-terms adblock --sources chrome_extensions --output csv

# All browser extensions
python software_finder.py --search-terms lastpass --sources chrome_extensions firefox_addons --output text
```

### Exclude extensions from search
```bash
# Search everything except browser extensions
python software_finder.py \
  --search-terms react \
  --exclude-sources chrome_extensions firefox_addons ie_extensions vscode_extensions \
  --output text
```

### Search development packages
```bash
# Find Python packages
python software_finder.py --search-terms django flask --sources python_packages --output csv

# Find NPM packages
python software_finder.py --search-terms express react --sources npm_packages --output json
```

## Multi-Team Operations

### Search across all teams interactively
```bash
# Will prompt you to select team or "0" for all teams
python software_finder.py --search-terms docker --output text
```

### Search all teams with command-line flag
```bash
python software_finder.py --all-teams --search-terms java --output csv
```

### Search all teams, exclude extensions
```bash
python software_finder.py \
  --all-teams \
  --search-terms python \
  --exclude-sources chrome_extensions firefox_addons vscode_extensions \
  --output text
```

### Compare software across teams
```bash
# Get CSV with team columns for analysis
python software_finder.py \
  --all-teams \
  --search-terms "microsoft office" \
  --output csv \
  --output-file office_by_team.csv
```

## Automation Examples

### Scheduled security audit (cron job)
```bash
#!/bin/bash
# Check for vulnerable Java versions daily

python software_finder.py \
  --headless \
  --fleet-id 4 \
  --search-terms java jdk jre \
  --sources programs \
  --output csv \
  --output-file "java_audit_$(date +%Y%m%d).csv"
```

### Generate weekly software inventory
```bash
#!/bin/bash
# Weekly inventory report for all teams

python software_finder.py \
  --headless \
  --all-teams \
  --search-terms docker python java node \
  --sources programs apps \
  --output json \
  --output-file "inventory_$(date +%Y%m%d).json"
```

### Check for unauthorized software
```bash
#!/bin/bash
# Alert if unauthorized software is found

python software_finder.py \
  --headless \
  --fleet-id 4 \
  --search-terms "bittorrent" "utorrent" "limewire" \
  --output csv \
  --output-file unauthorized_software.csv

# Check if file has results (more than header line)
if [ $(wc -l < unauthorized_software.csv) -gt 1 ]; then
    echo "⚠️ Unauthorized software detected!"
    # Send alert email, webhook, etc.
fi
```

### License compliance check
```bash
#!/bin/bash
# Find all hosts with Adobe products

python software_finder.py \
  --headless \
  --all-teams \
  --search-terms adobe acrobat photoshop illustrator \
  --sources programs apps \
  --output csv \
  --output-file adobe_licenses_$(date +%Y%m%d).csv
```

## Performance Optimization

### Large deployment - increase workers
```bash
# For 10,000+ hosts, use more parallel workers
python software_finder.py \
  --fleet-id 4 \
  --search-terms java \
  --max-workers 20 \
  --output text
```

### Targeted search to reduce API calls
```bash
# Be specific with search terms
python software_finder.py --search-terms "docker desktop" --sources apps --output text

# Instead of broad search like:
# python software_finder.py --search-terms docker
```

### Filter early to reduce processing
```bash
# Filter by source first to reduce dataset
python software_finder.py \
  --search-terms java \
  --sources programs \
  --exclude-terms "java se" \
  --max-workers 15 \
  --output json
```

## Real-World Use Cases

### Find all hosts needing Java updates
```bash
# Find Java versions for vulnerability patching
python software_finder.py \
  --fleet-id 4 \
  --search-terms java jdk openjdk \
  --sources programs \
  --exclude-terms "java se" \
  --output csv \
  --output-file java_update_candidates.csv
```

### Identify EOL software
```bash
# Find Python 2.x (end-of-life)
python software_finder.py \
  --all-teams \
  --search-terms python \
  --exclude-pattern "python\s*3" \
  --sources programs \
  --output text
```

### Track software deployment
```bash
# Monitor Docker rollout across teams
python software_finder.py \
  --all-teams \
  --search-terms docker "docker desktop" \
  --sources programs apps \
  --output csv \
  --output-file docker_deployment_status.csv
```

### Browser extension audit
```bash
# Security audit of all browser extensions
python software_finder.py \
  --all-teams \
  --search-terms "" \
  --sources chrome_extensions firefox_addons \
  --output csv \
  --output-file browser_extensions_audit.csv
```

### Generate executive report
```bash
# Human-readable text report for management
python software_finder.py \
  --all-teams \
  --search-terms java python docker kubernetes \
  --sources programs apps \
  --output text \
  --output-file executive_software_report.txt
```

## Tips & Tricks

1. **Use specific search terms** to reduce false positives
2. **Combine source filtering** with search terms for precision
3. **Use CSV output** for Excel/spreadsheet analysis
4. **Use JSON output** for programmatic processing
5. **Use text output** for human-readable reports
6. **Schedule regular reports** using cron for continuous monitoring
7. **Filter by source** to focus on relevant software types
8. **Increase max-workers** for large fleets (but watch API rate limits)
9. **Use headless mode** for automation and scripting
10. **Save output with dates** in filename for historical tracking
