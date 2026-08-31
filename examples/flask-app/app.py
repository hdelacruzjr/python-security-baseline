# STUB: deliberately vulnerable Flask app used to prove the scanners fire.
# Each function below should trip a specific rule. Do not fix them.
# TODO: hardcoded secret (gitleaks), SQL string concat (semgrep), eval (bandit),
#       pinned vulnerable dependency in requirements.txt (pip-audit),
#       root user + outdated base image in Dockerfile (trivy).
