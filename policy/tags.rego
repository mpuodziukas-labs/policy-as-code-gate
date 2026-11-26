package main

classifications := {"public", "internal", "confidential", "restricted"}

tagged_kinds := {"storage_bucket", "model_endpoint"}

deny contains msg if {
	input.kind in tagged_kinds
	not valid_owner
	msg := sprintf("TAG_OWNER_MISSING: %s needs a non-empty tags.owner", [resource_name])
}

deny contains msg if {
	input.kind in tagged_kinds
	not valid_classification
	msg := sprintf("TAG_CLASSIFICATION_INVALID: %s needs tags.data_classification in the allowed set", [resource_name])
}

valid_owner if {
	is_string(input.tags.owner)
	# at least one letter or digit: rejects "", whitespace, zero-width and punctuation-only values
	regex.match(`[\p{L}\p{N}]`, input.tags.owner)
}

valid_classification if {
	input.tags.data_classification in classifications
}
