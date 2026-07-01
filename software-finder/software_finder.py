#Software Finder - Austin Parker - python that was converted and augmented from bash of Dhruv Majumdar by Austin Parker
#aparker@packet415.com
#karmine@tutanota.com
#!/usr/bin/env python3
"""
Fleet Software Finder
Queries the Fleet API to find all hosts with specified software installed.

REQUIRED SETUP:
--------------
Option 1: Hardcode values below (edit the variables in CONFIGURATION section)
Option 2: Set environment variables before running:
    export FLEET_URL="https://your-fleet-instance.com"
    export FLEET_TOKEN="your-api-token-here"

Option 3: Pass as command-line arguments:
    --fleet-url "https://your-fleet-instance.com"
    --fleet-token "your-api-token-here"

USAGE EXAMPLES:
--------------
    # Search for Java (interactive fleet selection)
    python software_finder.py --search-terms java jdk jre --output text

    # Search for Chrome on specific fleet
    python software_finder.py --fleet-id 5 --search-terms chrome chromium --output csv

    # Search for Docker with custom output file
    python software_finder.py --search-terms docker --output-file docker_report.txt --output text
"""

# ============================================================
# CONFIGURATION - You can hardcode your values here
# ============================================================
# WARNING: Hardcoding tokens in files is a security risk if the file is shared
# or committed to version control. Only do this for personal use.

HARDCODED_FLEET_URL = ""
HARDCODED_FLEET_TOKEN = ""

# ============================================================

import argparse
import json
import os
import sys
import re
import requests
from typing import List, Dict, Any, Optional
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed


class FleetSoftwareFinder:
    def __init__(self, fleet_url: str, fleet_token: str):
        self.fleet_url = fleet_url.rstrip('/')
        self.fleet_token = fleet_token
        self.headers = {"Authorization": f"Bearer {fleet_token}"}
        self.use_fleet_filter = True

    def _api_call(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make an API call to Fleet."""
        url = f"{self.fleet_url}{endpoint}"
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error calling API: {e}", file=sys.stderr)
            sys.exit(1)

    def list_fleets(self) -> List[Dict[str, Any]]:
        """Get list of available fleets."""
        response = self._api_call("/api/v1/fleet/fleets")
        return response.get("fleets", [])

    def select_fleet(self, fleet_id: Optional[int] = None, all_teams: bool = False,
                    headless: bool = False) -> Optional[Dict[str, Any]]:
        """Select a fleet interactively or by ID. Returns None if all_teams is True."""
        fleets = self.list_fleets()

        if not fleets:
            print("No fleets found!", file=sys.stderr)
            sys.exit(1)

        # All teams mode
        if all_teams:
            print(f"Selected: All teams ({len(fleets)} teams)", file=sys.stderr)
            return None

        # Specific fleet by ID
        if fleet_id is not None:
            for fleet in fleets:
                if fleet["id"] == fleet_id:
                    print(f"Selected: {fleet['name']} (id: {fleet_id})", file=sys.stderr)
                    return fleet
            print(f"Invalid fleet ID: {fleet_id}", file=sys.stderr)
            sys.exit(1)

        # Headless mode requires fleet_id or all_teams
        if headless:
            print("ERROR: --headless mode requires either --fleet-id or --all-teams", file=sys.stderr)
            sys.exit(1)

        # Interactive selection
        print("\nAvailable fleets/teams:", file=sys.stderr)
        print("  [0] All teams (process all teams)", file=sys.stderr)
        for fleet in fleets:
            print(f"  [{fleet['id']}] {fleet['name']} — {fleet.get('host_count', 0)} hosts", file=sys.stderr)

        print("", file=sys.stderr)
        try:
            fleet_id = int(input("Enter the fleet ID (or 0 for all teams): "))

            if fleet_id == 0:
                print(f"Selected: All teams ({len(fleets)} teams)", file=sys.stderr)
                return None

            for fleet in fleets:
                if fleet["id"] == fleet_id:
                    print(f"Selected: {fleet['name']} (id: {fleet_id})", file=sys.stderr)
                    return fleet

            print(f"Invalid fleet ID: {fleet_id}", file=sys.stderr)
            sys.exit(1)
        except (ValueError, KeyboardInterrupt):
            print("\nInvalid input", file=sys.stderr)
            sys.exit(1)

    def test_fleet_filter(self, fleet_id: int) -> bool:
        """Test if fleet_id filter works on hosts endpoint."""
        print("Testing host filtering...", file=sys.stderr)

        response = self._api_call("/api/v1/fleet/hosts", {
            "fleet_id": fleet_id,
            "per_page": 5,
            "page": 0
        })

        hosts = response.get("hosts", [])
        if not hosts:
            print("  No hosts to test with", file=sys.stderr)
            return True

        fleet_match = sum(1 for h in hosts if h.get("fleet_id") == fleet_id)
        total = len(hosts)

        if total > 0 and fleet_match == total:
            print("  fleet_id filter is working", file=sys.stderr)
            return True
        else:
            print("  fleet_id filter not working — will filter client-side", file=sys.stderr)
            return False

    def find_software_titles(self, fleet_id: int, search_terms: List[str],
                            filter_pattern: Optional[str] = None,
                            exclude_terms: Optional[List[str]] = None,
                            exclude_pattern: Optional[str] = None,
                            sources: Optional[List[str]] = None,
                            exclude_sources: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Find software titles matching search terms, with exclusion support."""
        print(f"\nStep 1: Finding software titles for: {', '.join(search_terms)}...", file=sys.stderr)
        if sources:
            print(f"  Including sources: {', '.join(sources)}", file=sys.stderr)
        if exclude_sources:
            print(f"  Excluding sources: {', '.join(exclude_sources)}", file=sys.stderr)
        if exclude_terms:
            print(f"  Excluding terms: {', '.join(exclude_terms)}", file=sys.stderr)
        if exclude_pattern:
            print(f"  Excluding pattern: {exclude_pattern}", file=sys.stderr)

        raw_titles = []

        for search_term in search_terms:
            page = 0
            while page <= 50:
                response = self._api_call("/api/v1/fleet/software/titles", {
                    "query": search_term,
                    "fleet_id": fleet_id,
                    "per_page": 200,
                    "page": page
                })

                titles = response.get("software_titles", [])
                if not titles:
                    break

                raw_titles.extend(titles)

                meta = response.get("meta", {})
                if not meta.get("has_next_results", False):
                    break

                page += 1

        print(f"  API returned {len(raw_titles)} software titles (includes false positives)", file=sys.stderr)

        # Filter titles: only keep if name contains search terms
        filtered_titles = []
        excluded_count = 0
        excluded_by_source = 0

        for title in raw_titles:
            name = title.get("name", "")
            name_lower = name.lower()
            source = title.get("source", "unknown")

            # Include if matches search terms
            if not any(term.lower() in name_lower for term in search_terms):
                continue

            # Filter by source (include only specified sources)
            if sources:
                if source not in sources:
                    excluded_by_source += 1
                    continue

            # Filter by source (exclude specified sources)
            if exclude_sources:
                if source in exclude_sources:
                    excluded_by_source += 1
                    continue

            # Exclude if matches exclude terms (case-insensitive)
            if exclude_terms:
                if any(term.lower() in name_lower for term in exclude_terms):
                    excluded_count += 1
                    continue

            # Exclude if matches exclude pattern (case-insensitive regex)
            if exclude_pattern:
                try:
                    if re.search(exclude_pattern, name, re.IGNORECASE):
                        excluded_count += 1
                        continue
                except re.error as e:
                    print(f"  Warning: Invalid exclude pattern '{exclude_pattern}': {e}", file=sys.stderr)

            # Passed all filters, add it
            versions = [
                {"version_id": v["id"], "version": v["version"]}
                for v in title.get("versions", [])
            ]

            filtered_titles.append({
                "title_id": title["id"],
                "title_name": title["name"],
                "source": source,
                "versions": versions
            })

        # Remove duplicates
        seen = set()
        unique_titles = []
        for title in filtered_titles:
            key = (title["title_id"], title["title_name"])
            if key not in seen:
                seen.add(key)
                unique_titles.append(title)

        print(f"  After filtering: {len(unique_titles)} actual software titles", file=sys.stderr)
        if excluded_by_source > 0:
            print(f"  Excluded: {excluded_by_source} titles by source filter", file=sys.stderr)
        if excluded_count > 0:
            print(f"  Excluded: {excluded_count} titles matched exclusion filters", file=sys.stderr)
        print("", file=sys.stderr)
        print("  Software titles found:", file=sys.stderr)
        for title in unique_titles:
            print(f"    {title['title_name']} — {title['source']} — {len(title['versions'])} versions",
                  file=sys.stderr)
        print("", file=sys.stderr)

        return unique_titles

    def _fetch_hosts_for_version(self, fleet_id: int, title_name: str, version_id: int,
                                  version_str: str, source: str) -> List[Dict[str, Any]]:
        """Fetch all hosts for a single software version (handles pagination)."""
        results = []
        page = 0

        while page <= 100:
            params = {
                "software_version_id": version_id,
                "per_page": 200,
                "page": page
            }

            if self.use_fleet_filter:
                params["fleet_id"] = fleet_id

            response = self._api_call("/api/v1/fleet/hosts", params)
            hosts = response.get("hosts", [])

            if not hosts:
                break

            for host in hosts:
                # Filter client-side if needed
                if not self.use_fleet_filter and host.get("fleet_id") != fleet_id:
                    continue

                results.append({
                    "display_name": host.get("display_name") or host.get("hostname"),
                    "hostname": host.get("hostname"),
                    "host_id": host["id"],
                    "platform": host.get("platform"),
                    "os_version": host.get("os_version"),
                    "status": host.get("status"),
                    "software": [{
                        "name": title_name,
                        "version": version_str,
                        "source": source
                    }]
                })

            meta = response.get("meta", {})
            if not meta.get("has_next_results", False):
                break

            page += 1

        return results

    def get_hosts_per_version(self, fleet_id: int, titles: List[Dict[str, Any]],
                             max_workers: int = 10) -> List[Dict[str, Any]]:
        """Get hosts for each software version (parallelized for speed)."""
        print(f"Step 2: Finding hosts per software version (using {max_workers} parallel workers)...", file=sys.stderr)

        # Collect all version tasks
        version_tasks = []
        for title in titles:
            title_name = title["title_name"]
            source = title["source"]
            for version in title["versions"]:
                version_tasks.append({
                    "fleet_id": fleet_id,
                    "title_name": title_name,
                    "version_id": version["version_id"],
                    "version_str": version["version"],
                    "source": source
                })

        total_versions = len(version_tasks)
        print(f"  Processing {total_versions} software versions...", file=sys.stderr)

        # Process versions in parallel
        all_results = []
        completed = 0

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_task = {
                executor.submit(
                    self._fetch_hosts_for_version,
                    task["fleet_id"],
                    task["title_name"],
                    task["version_id"],
                    task["version_str"],
                    task["source"]
                ): task for task in version_tasks
            }

            # Process as they complete
            for future in as_completed(future_to_task):
                task = future_to_task[future]
                try:
                    results = future.result()
                    all_results.extend(results)
                    completed += 1

                    # Progress indicator
                    print(f"\r  Progress: {completed}/{total_versions} versions processed "
                          f"({len(all_results)} hosts found so far)".ljust(80),
                          end='', file=sys.stderr)

                except Exception as e:
                    print(f"\n  Error processing {task['title_name']} {task['version_str']}: {e}",
                          file=sys.stderr)
                    completed += 1

        print("\r" + " " * 80 + "\r", end='', file=sys.stderr)
        print(f"  Completed: {completed}/{total_versions} versions processed, {len(all_results)} total host entries",
              file=sys.stderr)
        print("", file=sys.stderr)

        return all_results

    def group_by_host(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group results by host ID, merging software lists."""
        print("Step 3: Grouping results by host...", file=sys.stderr)

        grouped = defaultdict(lambda: {
            "display_name": None,
            "hostname": None,
            "host_id": None,
            "platform": None,
            "os_version": None,
            "status": None,
            "software": []
        })

        for result in results:
            host_id = result["host_id"]
            if grouped[host_id]["host_id"] is None:
                grouped[host_id].update({
                    "display_name": result["display_name"],
                    "hostname": result["hostname"],
                    "host_id": result["host_id"],
                    "platform": result["platform"],
                    "os_version": result["os_version"],
                    "status": result["status"]
                })

            # Add software, avoiding duplicates
            for software in result["software"]:
                if software not in grouped[host_id]["software"]:
                    grouped[host_id]["software"].append(software)

        return sorted(grouped.values(), key=lambda x: x["display_name"] or x["hostname"])

    def find_software(self, fleet_id: Optional[int], search_terms: List[str],
                     filter_pattern: Optional[str] = None,
                     exclude_terms: Optional[List[str]] = None,
                     exclude_pattern: Optional[str] = None,
                     sources: Optional[List[str]] = None,
                     exclude_sources: Optional[List[str]] = None,
                     max_workers: int = 10,
                     all_teams: bool = False,
                     headless: bool = False) -> tuple[Optional[Dict[str, Any]], List[Dict[str, Any]]]:
        """Main workflow to find software."""
        # Step 0: Select fleet (or all teams)
        fleet = self.select_fleet(fleet_id, all_teams, headless)

        # All teams mode - fleet will be None if all teams selected (via flag or interactively)
        if fleet is None:
            return self._find_software_all_teams(search_terms, filter_pattern, exclude_terms,
                                                exclude_pattern, sources, exclude_sources, max_workers)

        # Single fleet mode
        fleet_id = fleet["id"]

        # Step 1: Test fleet filter
        self.use_fleet_filter = self.test_fleet_filter(fleet_id)
        print("", file=sys.stderr)

        # Step 2: Find software titles
        titles = self.find_software_titles(fleet_id, search_terms, filter_pattern,
                                          exclude_terms, exclude_pattern, sources, exclude_sources)

        if not titles:
            print("No software titles found!", file=sys.stderr)
            return fleet, []

        # Step 3: Get hosts per version
        results = self.get_hosts_per_version(fleet_id, titles, max_workers)

        # Step 4: Group by host
        grouped_results = self.group_by_host(results)

        return fleet, grouped_results

    def _find_software_all_teams(self, search_terms: List[str],
                                filter_pattern: Optional[str],
                                exclude_terms: Optional[List[str]],
                                exclude_pattern: Optional[str],
                                sources: Optional[List[str]],
                                exclude_sources: Optional[List[str]],
                                max_workers: int) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """Process all teams and combine results."""
        fleets = self.list_fleets()
        all_results = []

        print("\n" + "=" * 60, file=sys.stderr)
        print(f"Processing {len(fleets)} teams...", file=sys.stderr)
        print("=" * 60 + "\n", file=sys.stderr)

        for idx, fleet in enumerate(fleets, 1):
            fleet_id = fleet["id"]
            fleet_name = fleet["name"]

            print(f"\n[Team {idx}/{len(fleets)}] Processing: {fleet_name} (id: {fleet_id})", file=sys.stderr)
            print("-" * 60, file=sys.stderr)

            # Test fleet filter
            self.use_fleet_filter = self.test_fleet_filter(fleet_id)
            print("", file=sys.stderr)

            # Find software titles
            titles = self.find_software_titles(fleet_id, search_terms, filter_pattern,
                                              exclude_terms, exclude_pattern, sources, exclude_sources)

            if not titles:
                print(f"  No software found in {fleet_name}", file=sys.stderr)
                continue

            # Get hosts per version
            results = self.get_hosts_per_version(fleet_id, titles, max_workers)

            # Group by host
            grouped_results = self.group_by_host(results)

            # Add team metadata to each result
            for result in grouped_results:
                result["team_id"] = fleet_id
                result["team_name"] = fleet_name

            all_results.extend(grouped_results)

            print(f"  Found {len(grouped_results)} hosts with software in {fleet_name}", file=sys.stderr)

        # Create a summary "fleet" object for all teams
        summary_fleet = {
            "id": "all",
            "name": "All Teams",
            "host_count": sum(f.get("host_count", 0) for f in fleets)
        }

        print("\n" + "=" * 60, file=sys.stderr)
        print(f"All teams processing complete: {len(all_results)} total hosts", file=sys.stderr)
        print("=" * 60 + "\n", file=sys.stderr)

        return summary_fleet, all_results


def output_jsonl(results: List[Dict[str, Any]], output_file: str):
    """Write results to JSONL file."""
    with open(output_file, 'w') as f:
        for result in results:
            f.write(json.dumps(result) + '\n')
    print(f"  Results saved to: {output_file}", file=sys.stderr)


def output_json(results: List[Dict[str, Any]], output_file: str):
    """Write results to formatted JSON file."""
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"  Results saved to: {output_file}", file=sys.stderr)


def output_text(fleet: Dict[str, Any], results: List[Dict[str, Any]], output_file: str):
    """Write results to human-readable text file."""
    from datetime import datetime

    with open(output_file, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write(f"Fleet Software Report\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Fleet: {fleet['name']} (ID: {fleet['id']})\n")
        f.write(f"Total Hosts with Software: {len(results)}\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("\n" + "=" * 80 + "\n\n")

        # Check if this is an all-teams report (results have team_name field)
        is_all_teams = results and 'team_name' in results[0]

        if is_all_teams:
            # Group results by team
            from collections import defaultdict
            by_team = defaultdict(list)
            for result in results:
                by_team[result['team_name']].append(result)

            # Output grouped by team
            for team_name in sorted(by_team.keys()):
                team_results = by_team[team_name]
                f.write(f"\n{'=' * 80}\n")
                f.write(f"TEAM: {team_name} ({len(team_results)} hosts)\n")
                f.write(f"{'=' * 80}\n\n")

                for result in team_results:
                    f.write(f"Host: {result['display_name']}\n")
                    f.write(f"  Hostname: {result['hostname']}\n")
                    f.write(f"  Host ID: {result['host_id']}\n")
                    f.write(f"  Platform: {result['platform']}\n")
                    f.write(f"  OS Version: {result['os_version']}\n")
                    f.write(f"  Status: {result['status']}\n")
                    f.write(f"  Software Installed:\n")

                    for software in result['software']:
                        f.write(f"    - {software['name']} {software['version']} (source: {software['source']})\n")

                    f.write("\n")
        else:
            # Single team output
            for result in results:
                f.write(f"Host: {result['display_name']}\n")
                f.write(f"  Hostname: {result['hostname']}\n")
                f.write(f"  Host ID: {result['host_id']}\n")
                f.write(f"  Platform: {result['platform']}\n")
                f.write(f"  OS Version: {result['os_version']}\n")
                f.write(f"  Status: {result['status']}\n")
                f.write(f"  Software Installed:\n")

                for software in result['software']:
                    f.write(f"    - {software['name']} {software['version']} (source: {software['source']})\n")

                f.write("\n")

        f.write("=" * 80 + "\n")

    print(f"  Results saved to: {output_file}", file=sys.stderr)


def output_csv(results: List[Dict[str, Any]], output_file: str):
    """Write results to CSV file."""
    import csv

    # Check if this is an all-teams report
    is_all_teams = results and 'team_name' in results[0]

    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)

        if is_all_teams:
            writer.writerow(['Team Name', 'Team ID', 'Display Name', 'Hostname', 'Host ID',
                           'Platform', 'OS Version', 'Status', 'Software Name', 'Version', 'Source'])
            for result in results:
                for software in result['software']:
                    writer.writerow([
                        result.get('team_name', ''),
                        result.get('team_id', ''),
                        result['display_name'],
                        result['hostname'],
                        result['host_id'],
                        result['platform'],
                        result['os_version'],
                        result['status'],
                        software['name'],
                        software['version'],
                        software['source']
                    ])
        else:
            writer.writerow(['Display Name', 'Hostname', 'Host ID', 'Platform', 'OS Version',
                           'Status', 'Software Name', 'Version', 'Source'])
            for result in results:
                for software in result['software']:
                    writer.writerow([
                        result['display_name'],
                        result['hostname'],
                        result['host_id'],
                        result['platform'],
                        result['os_version'],
                        result['status'],
                        software['name'],
                        software['version'],
                        software['source']
                    ])

    print(f"  Results saved to: {output_file}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(
        description="""Find hosts with specified software in Fleet.

IMPORTANT: You must provide --search-terms (this is required!)
""",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
EXAMPLES:
---------
  # Search for Java software (interactive fleet selection)
  python software_finder.py --search-terms java jdk jre

  # Search for Chrome with human-readable output
  python software_finder.py --search-terms chrome chromium --output text

  # Search for Docker on specific fleet
  python software_finder.py --fleet-id 5 --search-terms docker --output text

  # Search for Java but exclude Java SE
  python software_finder.py --search-terms java jdk jre --exclude-terms "java se" javase --output text

  # Search for Java but only installed programs (no browser extensions)
  python software_finder.py --search-terms java --sources programs --output text

  # Search all but exclude browser extensions and IE extensions
  python software_finder.py --search-terms python --exclude-sources chrome_extensions firefox_addons ie_extensions --output text

  # Search across all teams (grouped by team)
  python software_finder.py --all-teams --search-terms python --output text

  # Headless mode for automation (requires --fleet-id or --all-teams)
  python software_finder.py --headless --fleet-id 4 --search-terms docker --output csv

  # Advanced: exclude using regex pattern
  python software_finder.py --search-terms java --exclude-pattern "SE|Runtime Environment" --output text

COMMON SOFTWARE SOURCES:
-----------------------
  programs              - Installed applications (most common)
  apps                  - macOS applications
  chrome_extensions     - Chrome browser extensions
  firefox_addons        - Firefox add-ons
  ie_extensions         - Internet Explorer extensions
  vscode_extensions     - VSCode extensions
  python_packages       - Python packages
  npm_packages          - NPM packages
  deb_packages          - Debian packages (Linux)
  rpm_packages          - RPM packages (Linux)

OUTPUT FORMATS:
--------------
  jsonl - One JSON object per line (default)
  json  - Pretty-formatted JSON array
  text  - Human-readable report (grouped by team if --all-teams)
  csv   - Spreadsheet format (includes team columns if --all-teams)
        """
    )

    parser.add_argument('--fleet-url',
                       default=os.environ.get('FLEET_URL') or HARDCODED_FLEET_URL or None,
                       help='Fleet URL (default: hardcoded value, $FLEET_URL env var, or this argument)')

    parser.add_argument('--fleet-token',
                       default=os.environ.get('FLEET_TOKEN') or HARDCODED_FLEET_TOKEN or None,
                       help='Fleet API token (default: hardcoded value, $FLEET_TOKEN env var, or this argument)')

    parser.add_argument('--fleet-id', type=int,
                       help='Fleet ID (if not provided, will prompt interactively)')

    parser.add_argument('--all-teams', action='store_true',
                       help='Process all teams/fleets (results grouped by team)')

    parser.add_argument('--search-terms', nargs='+', required=True,
                       help='Search terms for software (e.g., java jdk jre)')

    parser.add_argument('--filter-pattern',
                       help='Additional regex pattern to filter software names (advanced)')

    parser.add_argument('--exclude-terms', nargs='+',
                       help='Exclude software containing these terms (case-insensitive, e.g., "java se" javase)')

    parser.add_argument('--exclude-pattern',
                       help='Exclude software matching this regex pattern (case-insensitive, advanced)')

    parser.add_argument('--sources', nargs='+',
                       help='Only include software from these sources (e.g., programs apps chrome_extensions)')

    parser.add_argument('--exclude-sources', nargs='+',
                       help='Exclude software from these sources (e.g., ie_extensions chrome_extensions)')

    parser.add_argument('--output', choices=['jsonl', 'json', 'text', 'csv'],
                       default='jsonl',
                       help='Output format (default: jsonl)')

    parser.add_argument('--output-file',
                       help='Output filename (default: software_per_host.{ext})')

    parser.add_argument('--max-workers', type=int, default=10,
                       help='Number of parallel API requests (default: 10, increase for faster processing)')

    parser.add_argument('--headless', action='store_true',
                       help='Run without interactive prompts (requires --fleet-id or --all-teams)')

    args = parser.parse_args()

    # Validate required env vars
    if not args.fleet_url:
        print("\n" + "=" * 60, file=sys.stderr)
        print("ERROR: FLEET_URL not set!", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        print("Option 1 - Hardcode in file:", file=sys.stderr)
        print('  Edit HARDCODED_FLEET_URL = "https://your-fleet-instance.com"', file=sys.stderr)
        print("\nOption 2 - Set environment variable:", file=sys.stderr)
        print('  export FLEET_URL="https://your-fleet-instance.com"', file=sys.stderr)
        print("\nOption 3 - Pass as argument:", file=sys.stderr)
        print('  --fleet-url "https://your-fleet-instance.com"', file=sys.stderr)
        print("=" * 60 + "\n", file=sys.stderr)
        sys.exit(1)

    if not args.fleet_token:
        print("\n" + "=" * 60, file=sys.stderr)
        print("ERROR: FLEET_TOKEN not set!", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        print("Option 1 - Hardcode in file:", file=sys.stderr)
        print('  Edit HARDCODED_FLEET_TOKEN = "your-api-token-here"', file=sys.stderr)
        print("\nOption 2 - Set environment variable:", file=sys.stderr)
        print('  export FLEET_TOKEN="your-api-token-here"', file=sys.stderr)
        print("\nOption 3 - Pass as argument:", file=sys.stderr)
        print('  --fleet-token "your-api-token-here"', file=sys.stderr)
        print("\nTo get your API token:", file=sys.stderr)
        print("  1. Log into your Fleet instance", file=sys.stderr)
        print("  2. Go to Settings > Account", file=sys.stderr)
        print("  3. Create or copy your API token", file=sys.stderr)
        print("=" * 60 + "\n", file=sys.stderr)
        sys.exit(1)

    # Determine output filename
    if args.output_file:
        output_file = args.output_file
    else:
        ext_map = {'jsonl': 'jsonl', 'json': 'json', 'text': 'txt', 'csv': 'csv'}
        ext = ext_map[args.output]
        software_name = args.search_terms[0].replace(' ', '_')
        output_file = f"{software_name}_per_host.{ext}"

    # Run the finder
    finder = FleetSoftwareFinder(args.fleet_url, args.fleet_token)
    fleet, results = finder.find_software(
        fleet_id=args.fleet_id,
        search_terms=args.search_terms,
        filter_pattern=args.filter_pattern,
        exclude_terms=args.exclude_terms,
        exclude_pattern=args.exclude_pattern,
        sources=args.sources,
        exclude_sources=args.exclude_sources,
        max_workers=args.max_workers,
        all_teams=args.all_teams,
        headless=args.headless
    )

    # Output results
    print("", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    if fleet:
        print(f"  Fleet: {fleet['name']} (id: {fleet['id']})", file=sys.stderr)
    print(f"  Hosts with Software: {len(results)}", file=sys.stderr)

    if results:
        if args.output == 'jsonl':
            output_jsonl(results, output_file)
        elif args.output == 'json':
            output_json(results, output_file)
        elif args.output == 'text':
            if fleet is None:
                # Create a summary fleet object for all-teams
                fleet = {"name": "All Teams", "id": "all"}
            output_text(fleet, results, output_file)
        elif args.output == 'csv':
            output_csv(results, output_file)

        print("=" * 60, file=sys.stderr)
        print("", file=sys.stderr)

        # Print summary to stderr
        if args.all_teams:
            # Group by team for summary
            from collections import defaultdict
            by_team = defaultdict(list)
            for result in results:
                by_team[result.get('team_name', 'Unknown')].append(result)

            print("Hosts with software (by team):", file=sys.stderr)
            for team_name in sorted(by_team.keys()):
                team_results = by_team[team_name]
                print(f"\n  {team_name}: {len(team_results)} hosts", file=sys.stderr)
                for result in team_results[:5]:  # Show first 5 per team
                    software_list = ", ".join([f"{s['name']} {s['version']}" for s in result['software']])
                    print(f"    {result['display_name']} — {software_list}", file=sys.stderr)
                if len(team_results) > 5:
                    print(f"    ... and {len(team_results) - 5} more", file=sys.stderr)
        else:
            print("Hosts with software:", file=sys.stderr)
            for result in results[:20]:  # Show first 20
                software_list = ", ".join([f"{s['name']} {s['version']}" for s in result['software']])
                print(f"  {result['display_name']} — {software_list}", file=sys.stderr)
            if len(results) > 20:
                print(f"  ... and {len(results) - 20} more (see output file)", file=sys.stderr)
    else:
        print("  No hosts found with specified software", file=sys.stderr)
        print("=" * 60, file=sys.stderr)


if __name__ == "__main__":
    main()
