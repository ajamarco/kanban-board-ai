# Scripts Agent Guide

This folder contains cross-platform scripts for starting and stopping the local Dockerized app.

## Linux

- Start: `scripts/start-linux.sh`
- Stop: `scripts/stop-linux.sh`

## macOS

- Start: `scripts/start-mac.sh`
- Stop: `scripts/stop-mac.sh`

## Windows (PowerShell)

- Start: `scripts/start-windows.ps1`
- Stop: `scripts/stop-windows.ps1`

## Behavior

- Start scripts run `docker compose up --build -d` from project root.
- Stop scripts run `docker compose down --remove-orphans` from project root.
