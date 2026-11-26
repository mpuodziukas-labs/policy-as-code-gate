package main

allowed_models := {"acme-small-1", "acme-medium-2"}

deny contains msg if {
	input.kind == "model_endpoint"
	not input.public == false
	msg := sprintf("ENDPOINT_PUBLIC: endpoint %s must set public to false", [resource_name])
}

deny contains msg if {
	input.kind == "model_endpoint"
	not model_allowed
	msg := sprintf("MODEL_NOT_ALLOWED: endpoint %s uses a model outside the allowed list", [resource_name])
}

model_allowed if {
	input.model in allowed_models
}
