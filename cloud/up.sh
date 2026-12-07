#!/bin/zsh
# up.sh <n>: create n render machines (film-r1…rn) in $NEBIUS_PROJECT_ID: 1 × RTX PRO 6000, 100 GiB system disk from the tested GPU image, a public IP, our SSH key via cloud-init
cd ${0:A:h}; export NO_COLOR=1; P=${NEBIUS_PROJECT_ID:?set NEBIUS_PROJECT_ID}; S=${NEBIUS_SUBNET_ID:?set NEBIUS_SUBNET_ID}; IMG=${NEBIUS_IMAGE_ID:-computeimage-e07j304k445ahkje7t}   # ubuntu24.04 + NVIDIA 580 driver (public image)
for i in $(seq 1 $1); do
  nebius compute instance create --parent-id $P --name film-r$i \
    --resources-platform gpu-rtx6000-a --resources-preset 1gpu-24vcpu-218gb \
    --boot-disk-attach-mode read_write --boot-disk-managed-disk-name film-r$i-boot --boot-disk-managed-disk-type network_ssd \
    --boot-disk-managed-disk-size-gibibytes 100 --boot-disk-managed-disk-source-image-id $IMG \
    --network-interfaces "[{\"name\": \"eth0\", \"ip_address\": {}, \"public_ip_address\": {}, \"subnet_id\": \"$S\"}]" \
    --cloud-init-user-data "$(sed "s|SSH_PUBLIC_KEY|$(cat ${SSH_PUBLIC_KEY_FILE:-$HOME/.ssh/id_ed25519.pub})|" cloud-init.yaml)" --format json > .r$i.json 2> .r$i.err &
done
wait
# any that did not come up (no capacity, or the tenant's shared public-IP quota is used up) are deleted again; the rest go in ./hosts
: > hosts
for id in $(nebius compute instance list --parent-id $P --format json | jq -r '.items[] | select(.status.state != "RUNNING") | .metadata.id'); do nebius compute instance delete --id $id > /dev/null 2>&1; done
nebius compute instance list --parent-id $P --format json | jq -r '.items[] | select(.status.state == "RUNNING") | .status.network_interfaces[0].public_ip_address.address | split("/")[0]' > hosts
echo "$(wc -l < hosts | tr -d ' ') of $1 up: $(tr '\n' ' ' < hosts)"
