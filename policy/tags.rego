package main

classifications := {"public", "internal", "confidential", "restricted"}

tagged_kinds := {"storage_bucket", "model_endpoint"}

deny contains msg if {
	input.kind in tagged_kinds
	not valid_owner
	msg := sprintf("TAG_OWNER_MISSING: %s needs a non-empty tags.owner", [input.name])
}

deny contains msg if {
	input.kind in tagged_kinds
	not valid_classification
	msg := sprintf("TAG_CLASSIFICATION_INVALID: %s needs tags.data_classification in the allowed set", [input.name])
}

valid_owner if {
	is_string(input.tags.owner)
	input.tags.owner != ""
}

valid_classification if {
	input.tags.data_classification in classifications
}
