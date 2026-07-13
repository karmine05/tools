# Tools

A collection of command-line utilities.

## Tools

### [software-finder](software-finder/)

Python tool to query the Fleet API and find all hosts with specified software installed across your Fleet instance.

- **Original Bash Script**: Dhruv Majumdar (karmine@tutanota.com)
- **Python Port & Enhancements**: [Austin Parker](https://github.com/8bitaustin) (austin@packet415.com)

### [vulnerability-exporter](vulnerability-exporter/)

Python tool to export per-host vulnerability data (CVE, CVSS, EPSS, CISA KEV, fix version) from the Fleet API, for a single host or a batch of hosts, in multiple output formats. The inverse of software-finder: takes hosts, exports their CVEs.

- **Author**: Dhruv Majumdar (karmine@tutanota.com)
