# Change Log

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/) and this project adheres to [Semantic Versioning](https://semver.org/)

## [4.2.0] 2026-12-09

### Changed

- updated dependencies and template
- Client Secret and Password are password parameters now: the values are hidden in the
  task form and stored encrypted, in the task configuration as well as in a project export.
  Existing tasks keep working and are encrypted the next time they are saved. Both values
  can still be supplied through the config port. A project imported into a deployment with
  a different encryption key needs them entered again.

## [4.1.0] 2026-08-04

### Changed

- Updated dependencies and template
- Exchanged cmempy dependent code with cmem-client equivalent

## [4.0.0] 2024-10-16

### Changed

- Update of dependencies and template
- validation of python 3.13 compatibility

### Breaking Change

- Requires python 3.13 now (>= CMEM 25.3.x)


## [3.0.0] 2025-07-04

### Changed

- upgrade template (cmem-plugin-base 4.12.1)
- upgrade requests-oauthlib to 2.0.0

## [2.0.0] 2023-07-13

### Changed

- upgrade template to 5.0.2 (python 3.11, CMEM 23.2, cmem-plugin-base 4)
- dependency updates

## [1.0.0]

### Added

- initial version supporting Client Credentials and Password Grant Type

