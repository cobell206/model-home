# Security

## Report privately

To report a suspected vulnerability or disclosure of private material, open a GitHub security advisory using **Security → Report a vulnerability** in this repository. Keep the report private. If private reporting is unavailable, ask a maintainer to enable it without disclosing details in public.

Describe the affected revision, expected behavior, impact and steps to reproduce using a fictional example. Remove credentials, personal details, real home data and machine paths. Keep sensitive files and working exploits out of issues and pull requests.

## Local trust boundary

Project modules execute Python. Review them and their dependencies before running the CLI. Serve only a freshly packed site. The site check compares the stage with trusted sources and can pass for a private scan-enabled project. Complete the [manual review](docs/privacy.md) before sharing any output.
