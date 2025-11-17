# GEPIA-filter
This program helps to filter desired genes in GEPIA.

This repository contains the following files:
- **GSE45670.xlsx**. This excel file contains several genes that have an impact on ESCA. Our goal is to filter the genes by particular criteria (HR > 1 & p < 0.05).
- **filter.py**. This code is the primitive version of the filter: syncIO. It's easy to code and understand at the expense of long processing time.
- **filter_plus.py**. This is the advanced version of the filter: asynIO. To manage parallel url requests, I use `requests-future`. The most challenging part of coding was how to figure out whether all futures come to end: if the main thread quits (interpreter shuts down) before all futures end, new futures will no longer be able to schedule, leading to exception. To tackle it, I use `session.executor.shutdown(wait=True)` before the end of the code to block it. Also, it makes it possible to write all adequate genes automatically to an excel file.
- **gene.pdf**. This is a temporary file created by the primitive version of filter. Afterwards I found a way to read the pdf without saving the instance on the local computer: package io.