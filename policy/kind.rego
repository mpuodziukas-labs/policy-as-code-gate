package main

# Fail closed: an input that is not a recognised resource kind is denied, so an
# empty file, `{}`, a scalar, or a mistyped kind cannot pass by matching no rule.
# `tagged_kinds` is defined in tags.rego.

deny contains msg if {
	not known_kind
	msg := "KIND_UNKNOWN: input kind must be storage_bucket or model_endpoint"
}

known_kind if input.kind in tagged_kinds

# Deny messages name the resource; a missing `name` must not silence a rule.
resource_name := object.get(input, "name", "<unnamed>")
