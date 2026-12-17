---
title: Veridian Legal Intelligence
layout: default
---

# Intelligence beyond legal research

An investor offers USD 18 million for 80% of a software company. Can the deal close if one shareholder still needs to sign? Check the Project Atlas files, see which document supports the answer, and ask a reviewer to follow up.

{% if page.demo_url %}
[Try the interactive demo]({{ page.demo_url }}) ·
{% endif %}
[View the source code and local setup]({{ site.github.repository_url }}#try-it)

![Project Atlas showing the missing signature and the request sent to Admin]({{ 'screenshots/interactive-demo.png' | relative_url }})

## A quick walkthrough

1. Open **Project Atlas** in **Matters** and skim the case.
2. In **Documents**, open **Due Diligence Correspondence** to see whose signature is missing.
3. In **AI Agent**, ask **“Can we finish buying the business?”** Open the evidence behind the answer, then switch to **Admin** to follow up.
4. Open **History and Reports** to see the saved findings and download a report.

## What’s under the hood

The guided demo uses predefined checks and needs no key. In live mode, the OpenAI Agents SDK lets the model choose tools to search documents, compare records, or run calculations in Python. The app carries forward recent conversation and review status, checks the returned citations, and lets a reviewer decide whether to close an issue.

Veridian uses sample records for demonstration. See the [README]({{ site.github.repository_url }}#use-live-ai-in-the-same-demo) for the local live AI setup.
