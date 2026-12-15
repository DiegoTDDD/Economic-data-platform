# Spec: a fresh snapshot and a dashboard without raw labels

## Problem
The public dashboard read a snapshot refreshed once a month, so on 15 Dec it showed Bitcoin
prices up to 4 Dec. Its charts were labelled with field names (`close_price`, `date`), and the
title and tabs carried emoji.

## Requirement
- The `refresh-snapshot` workflow runs every Monday (and on demand); the dashboard caption says so.
- Chart axes read Date, Close (USD) and Volume (USD); titles and tabs are plain text.
- README describes the weekly refresh.

## Tasks
- [x] T1 Weekly schedule; README
- [x] T2 Labels, titles, tabs, sidebar
- [x] T3 Run the refresh once and check the live app
