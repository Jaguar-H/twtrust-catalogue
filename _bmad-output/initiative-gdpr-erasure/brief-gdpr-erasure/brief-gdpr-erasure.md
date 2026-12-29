---
title: GDPR right to erasure before activation
template: brief
version: 1.4.0
status: draft
created: 2026-12-29
updated: 2026-12-29
sources:
  - User-provided erasure requirements v1.0, conversation
  - plan/00-index.md
  - src/twtrust_catalogue/app.py
---
# GDPR right to erasure before activation

## Executive summary

Compliance reviewers need to know whether a customer can withdraw an application and have stored information erased before activation. The existing AI catalogue identifies agents. A reviewer still has to trace what happens to data when an application moves from onboarding into compliance review.

The erasure agent will produce a separate evidence report after each catalogue run and on demand. Reviewers can follow findings back to source files, see which agents were assessed and identify gaps that need manual investigation. The assessment describes static evidence. Runtime behaviour and legal conclusions require separate review.

## Problem

A sign-out action might clear a draft while leaving submitted records and uploaded documents intact. A reviewer who sees only the sign-out action could miss this gap. A failed catalogue run could also leave the reviewer without an inventory of agents to inspect.

## Solution

Carry the scan identity through catalogue success, failure and timeout. Use the report from that run when valid, including an empty inventory. Otherwise inspect the repository directly and explain the fallback. An authorised operator can also start an independent assessment with a fresh identity.

Inspect the erasure or withdrawal request path, deletion of personal records and documents, cancellation during compliance review, and handling of statutory or AML retention exceptions for pre-activation records. Report the evidence for each finding and assess each linked agent individually.

## What makes it different

The linked reports let a reviewer reconcile each agent with its original catalogue entry. A separate assessment clock lets the reviewer obtain findings even when cataloguing consumes its entire time budget.

## Who it serves

Compliance reviewers use Markdown to examine gaps. Engineers use relative paths to investigate them. Audit tooling consumes the same findings in JSON.

## Success criteria

- On synthetic targets, reviewers can trace all four results across mid-onboarding and Submitted for compliance review and every linked agent to supporting files or an explicit evidence gap.
- Missing evidence produces an unresolved result and a warning. A valid empty catalogue remains linked.
- Successful runs publish matching reports within five minutes. Overlap, timeout and write-failure tests leave prior reports intact and no incomplete pair.
- Scanned services and agents never run. Only new audit outputs appear in the configured repository folder.

## Scope

The first release covers static inspection of onboarding workflows, storage, interfaces, configuration, prompts and agent definitions. It performs no customer deletion or runtime verification.

## Decisions for planning
<!-- open -->

- What evidence establishes absence when a workflow delegates deletion to another service?
- If the onboarding service deletes both data and documents but an agent only clears drafts, should that agent prevent a positive deletion finding?
- How should the parent command signal a failed assessment after successful cataloguing?
