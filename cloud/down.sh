#!/bin/zsh
# down.sh: delete every render machine in this project (their managed boot disks go with them), then show that nothing is left
cd ${0:A:h}; export NO_COLOR=1; P=${NEBIUS_PROJECT_ID:?set NEBIUS_PROJECT_ID}
for id in $(nebius compute instance list --parent-id $P --format json | jq -r '.items[]?.metadata.id'); do nebius compute instance delete --id $id > /dev/null 2>&1 & done; wait
echo "instances: $(nebius compute instance list --parent-id $P --format json | jq -r '[.items[]?.metadata.name] | join(" ")')"
echo "disks: $(nebius compute disk list --parent-id $P --format json | jq -r '[.items[]?.metadata.name] | join(" ")')"
