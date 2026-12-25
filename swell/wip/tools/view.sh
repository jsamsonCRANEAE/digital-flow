#!/bin/bash
# Prints the page without its huge embedded data, one numbered line each, so it can be read. view.sh [page] > my.txt
sed -E 's/(base64,|<script type="text\/plain" id="tape"[^>]*>)[A-Za-z0-9+\/=]{200,}/\1…DATA…/g' "${1:-/home/user/digital-flow/swell/index.html}" | grep -n '' 
