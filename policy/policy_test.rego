package main

good_bucket := {
	"kind": "storage_bucket",
	"name": "b1",
	"public_access": false,
	"encryption": {"enabled": true},
	"tags": {"owner": "team-a", "data_classification": "internal"},
}

good_endpoint := {
	"kind": "model_endpoint",
	"name": "e1",
	"model": "acme-small-1",
	"public": false,
	"tags": {"owner": "team-a", "data_classification": "internal"},
}

with_tags(base, tags) := object.union(object.remove(base, ["tags"]), {"tags": tags})

has_code(msgs, code) if {
	some m in msgs
	startswith(m, code)
}

test_R0_good_bucket_clean if {
	count(deny) == 0 with input as good_bucket
}

test_R0_good_endpoint_clean if {
	count(deny) == 0 with input as good_endpoint
}

test_R1_public_bucket_denied if {
	has_code(deny, "BUCKET_PUBLIC") with input as object.union(good_bucket, {"public_access": true})
}

test_R1_missing_public_field_denied if {
	has_code(deny, "BUCKET_PUBLIC") with input as object.remove(good_bucket, ["public_access"])
}

test_R2_unencrypted_bucket_denied if {
	has_code(deny, "BUCKET_UNENCRYPTED") with input as object.union(good_bucket, {"encryption": {"enabled": false}})
}

test_R2_missing_encryption_denied if {
	has_code(deny, "BUCKET_UNENCRYPTED") with input as object.remove(good_bucket, ["encryption"])
}

test_R3_public_endpoint_denied if {
	has_code(deny, "ENDPOINT_PUBLIC") with input as object.union(good_endpoint, {"public": true})
}

test_R4_unlisted_model_denied if {
	has_code(deny, "MODEL_NOT_ALLOWED") with input as object.union(good_endpoint, {"model": "other-model-9"})
}

test_R5_missing_owner_denied if {
	has_code(deny, "TAG_OWNER_MISSING") with input as with_tags(good_bucket, {"data_classification": "internal"})
}

test_R5_empty_owner_denied if {
	has_code(deny, "TAG_OWNER_MISSING") with input as with_tags(good_endpoint, {"owner": "", "data_classification": "internal"})
}

test_R6_missing_classification_denied if {
	has_code(deny, "TAG_CLASSIFICATION_INVALID") with input as with_tags(good_bucket, {"owner": "team-a"})
}

test_R5_whitespace_owner_denied if {
	has_code(deny, "TAG_OWNER_MISSING") with input as with_tags(good_bucket, {"owner": " \t", "data_classification": "internal"})
}

test_R5_zero_width_owner_denied if {
	has_code(deny, "TAG_OWNER_MISSING") with input as with_tags(good_bucket, {"owner": "\u200b", "data_classification": "internal"})
}

test_R10_empty_object_denied if {
	has_code(deny, "KIND_UNKNOWN") with input as {}
}

test_R10_scalar_denied if {
	has_code(deny, "KIND_UNKNOWN") with input as "storage_bucket"
}

test_R10_null_denied if {
	has_code(deny, "KIND_UNKNOWN") with input as null
}

test_R10_mistyped_kind_denied if {
	has_code(deny, "KIND_UNKNOWN") with input as object.union(good_bucket, {"kind": "storage-bucket"})
}

test_R10_known_kind_not_flagged if {
	not has_code(deny, "KIND_UNKNOWN") with input as good_bucket
}

test_R10_missing_name_still_denied if {
	has_code(deny, "BUCKET_PUBLIC") with input as {"kind": "storage_bucket"}
	has_code(deny, "TAG_OWNER_MISSING") with input as {"kind": "model_endpoint"}
}

test_R4_prefix_lookalike_model_denied if {
	has_code(deny, "MODEL_NOT_ALLOWED") with input as object.union(good_endpoint, {"model": "acme-evil-9"})
}

test_R4_second_listed_model_allowed if {
	not has_code(deny, "MODEL_NOT_ALLOWED") with input as object.union(good_endpoint, {"model": "acme-medium-2"})
}

test_R6_secret_classification_denied if {
	has_code(deny, "TAG_CLASSIFICATION_INVALID") with input as with_tags(good_bucket, {"owner": "team-a", "data_classification": "secret"})
}

test_R6_restricted_classification_allowed if {
	not has_code(deny, "TAG_CLASSIFICATION_INVALID") with input as with_tags(good_bucket, {"owner": "team-a", "data_classification": "restricted"})
}

test_R6_public_classification_allowed if {
	not has_code(deny, "TAG_CLASSIFICATION_INVALID") with input as with_tags(good_bucket, {"owner": "team-a", "data_classification": "public"})
}

test_R10_unlisted_kind_denied if {
	has_code(deny, "KIND_UNKNOWN") with input as object.union(good_bucket, {"kind": "k8s_pod"})
}

test_R5_punctuation_owner_denied if {
	has_code(deny, "TAG_OWNER_MISSING") with input as with_tags(good_bucket, {"owner": "!!!---", "data_classification": "internal"})
}

test_R5_symbol_owner_denied if {
	has_code(deny, "TAG_OWNER_MISSING") with input as with_tags(good_bucket, {"owner": "$+", "data_classification": "internal"})
}

test_R5_combining_mark_owner_denied if {
	has_code(deny, "TAG_OWNER_MISSING") with input as with_tags(good_bucket, {"owner": "\u0301", "data_classification": "internal"})
}

test_R6_bad_classification_denied if {
	has_code(deny, "TAG_CLASSIFICATION_INVALID") with input as with_tags(good_endpoint, {"owner": "team-a", "data_classification": "secret-ish"})
}
