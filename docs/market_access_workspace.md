# Market Access Evidence Workspace

## Purpose
This module demonstrates an auditable workflow for organising pricing observations, reimbursement evidence, payer-policy references and excerpts extracted from research documents.

## Evidence model
- `research_sources`: source metadata and verification state.
- `pricing_observations`: amount, currency, price type, unit basis, effective date and source link.
- `reimbursement_evidence`: status, restrictions, effective date and supporting source.
- `payer_policies`: payer type and policy summary with provenance.
- `extracted_findings`: page-level excerpts awaiting human review.

## Review principles
1. An extracted excerpt is a candidate, not a validated fact.
2. Reviewers must inspect the original document and cited page.
3. Price comparisons require compatible currency, price type, pack size and effective period.
4. Missing reimbursement information must remain unknown, not be interpreted as non-reimbursement.
5. Synthetic demonstration rows must never be represented as real-world evidence.

## Current limitations
- PDF extraction is text-based and uses deterministic phrase matching; scanned PDFs need OCR, which is not currently included.
- No currency conversion is performed.
- The sample evidence is fictional and has no external URLs.
- User-uploaded PDF files are processed in memory; extracted text is stored as excerpts, not as a permanent copy of the source PDF.
- Authentication and role-based access controls are not implemented. Do not upload confidential or proprietary documents to a publicly deployed instance.
