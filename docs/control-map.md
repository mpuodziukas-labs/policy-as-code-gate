# Control map

This map shows which framework areas each check supports evidence for. It is not a compliance or certification claim.

Rows come from `policy/*.rego`, `gate.py` and [control-table.md](control-table.md). The area names are the author's orientation at area level, with no clause numbers. SOC 2 entries use the public Trust Services Criteria CC series categories. A blank cell means no real link was found.

| control (code) | what the gate checks | SOC 2 category | NIST AI RMF function | ISO/IEC 42001 area | EU AI Act |
|---|---|---|---|---|---|
| BUCKET_PUBLIC | a storage bucket sets `public_access: false`; a missing or mistyped field is denied | CC6 logical access | Manage | operational controls | |
| BUCKET_UNENCRYPTED | a storage bucket sets `encryption.enabled: true` | CC6 logical access | Manage | operational controls | |
| ENDPOINT_PUBLIC | a model endpoint sets `public: false` | CC6 logical access | Manage | operational controls | |
| MODEL_NOT_ALLOWED | an endpoint `model` is in the allowed list in `policy/model_endpoint.rego` | CC8 change management | Govern | operational controls, third-party and supplier relationships | |
| TAG_OWNER_MISSING | `tags.owner` is a string with at least one letter or digit | CC1 control environment | Govern | leadership, roles and responsibilities | |
| TAG_CLASSIFICATION_INVALID | `tags.data_classification` is public, internal, confidential or restricted | CC6 logical access | Map | operational controls, data management | |
| KIND_UNKNOWN | the `kind` is `storage_bucket` or `model_endpoint`; empty, mistyped and unknown input is denied | CC7 system operations | Measure | operational controls | |
| zero tests evaluated (`gate.py`) | the run evaluated at least one policy test, so an empty top-level array fails | CC7 system operations | Measure | performance evaluation | |
| duplicate key (`gate.py`) | a JSON or YAML file that repeats a key in one mapping is rejected before conftest runs | CC8 change management | Measure | operational controls | |

## Limitations

- The map is evidence orientation, not an assessment. No auditor, assessor or framework body has reviewed it.
- The checks run on config files with an invented schema. They show a rule fires on a synthetic input, not that any real system has the control in place or operating.
- Area-level links are loose. One check can support evidence for several areas, and the cells above list the closest area only.
- No EU AI Act link is claimed. The gate checks configuration settings, not the obligations of any AI system provider or deployer. Verify against the primary text and have a licensed attorney review before relying on any link.
- `--report-only` runs every check but exits 0. A run in that mode is evidence that a check ran, not that anything was blocked.
- Seven rules over two resource kinds. Coverage of any framework area is partial by construction.
