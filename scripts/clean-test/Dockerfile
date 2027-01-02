# The Linux machine of the local test (run.sh): what act uses in place of GitHub's ubuntu-latest, pinned by digest.
FROM catthehacker/ubuntu:act-latest@sha256:6a02a73c40afee2b08159858a4c57fc1977da4c6f53a2e9b807f7677f16616f1
RUN apt-get update && apt-get install -y --no-install-recommends rsync && rm -rf /var/lib/apt/lists/*
# The base lets other users write here, which pip-audit refuses; GitHub's runner does not.
RUN mkdir -p /root/.cache && chmod 700 /root/.cache
