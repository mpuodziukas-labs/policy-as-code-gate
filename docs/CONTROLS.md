# Controls

This is a control template, not an operating control. Each row names a NIST control this repo supports and the command that shows it. "Supports" means the repo is evidence toward the control. It does not mean that any system has put the control in place or that the control works there.

<!-- controls:begin sha=be24c6e7 -->
| framework | control | control title | what this repo does | proving command |
|---|---|---|---|---|
| NIST SP 800-53 Rev 5 | CM-6 | Configuration Settings | Checks every fixture config against the policy and exits 1 on any miss | `python3 verify.py` |
| NIST AI RMF 1.0 | GOVERN 6.1 | Third-party software and data risks | Denies a model endpoint that uses a model outside the allowed list | `python3 verify.py` |
| NIST SP 800-53 Rev 5 | SA-11 | Developer Testing and Evaluation | Runs the policy unit tests and the fixture checks | `make test` |
| NIST SSDF (SP 800-218) | PW.9 | Configure Software to Have Secure Settings by Default | Keeps the allowed-model list as the default-deny setting for endpoints | `python3 verify.py` |
<!-- controls:end -->

The OSCAL file [controls/assessment-results.json](controls/assessment-results.json) also holds the 3 SP 800-53 and AI RMF rows. The receipts-to-oscal tool wrote it in OSCAL 1.1.x from one run of each command. It leaves out the CSF 2.0, SSDF and AI 600-1 rows, because the tool reads only SP 800-53 and AI RMF ids. A script writes this page. To change it, edit the row source and rebuild.
