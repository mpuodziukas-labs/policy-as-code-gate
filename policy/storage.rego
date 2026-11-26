package main

# Synthetic config schema: kind, name, public_access, encryption.enabled, tags.

deny contains msg if {
	input.kind == "storage_bucket"
	not input.public_access == false
	msg := sprintf("BUCKET_PUBLIC: bucket %s must set public_access to false", [resource_name])
}

deny contains msg if {
	input.kind == "storage_bucket"
	not input.encryption.enabled == true
	msg := sprintf("BUCKET_UNENCRYPTED: bucket %s must set encryption.enabled to true", [resource_name])
}
