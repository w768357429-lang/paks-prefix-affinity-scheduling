# Ethics and Data Compliance

## Summary

**N/A (not applicable).** This study is a pure discrete-event simulation of LLM serving systems.

- It does not involve human subjects, animals, or personally identifiable information (PII).
- It does not collect or process personal data.
- Synthetic requests are generated from published workload parameters and fixed random seeds.
- Replay of public traces uses only arrival timestamps and request/output length distributions, which contain no user identifiers.

## Consistency with the manuscript

The back-matter *Ethics approval* statement of the manuscript states the same position.

## Third-party datasets

The Azure LLM inference traces and BurstGPT are published by their respective authors under their original terms. This repository only documents download locations and filenames (`data/raw/README.md`); it does not redistribute those datasets or modify their licenses. No sensitive or confidential datasets are used, and no anonymization or de-identification procedure is required.
