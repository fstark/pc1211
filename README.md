# PC-1211 on the Micral Portal

A Sharp PC-1211 reimplemented in 8085 assembly for the R2E/CCMC Portal.
No ROM dump exists; behavior comes from the manuals and from measurements on
a real PC-1211.

* [docs/Plan.md](docs/Plan.md): the plan and the decisions behind it.
* [docs/Oracle_Tests.md](docs/Oracle_Tests.md): measurements to take on the
  real PC-1211; the ground truth for the implementation.
* [docs/PC-1211_Manual_Reference.md](docs/PC-1211_Manual_Reference.md):
  extracted reference from the instruction manual.
* [docs/PC-1211_Service_Manual_Notes.md](docs/PC-1211_Service_Manual_Notes.md):
  RAM map, buffers and 12-digit arithmetic from the service manual.
* [docs/Clarifications.md](docs/Clarifications.md): early decisions on
  behavior; the manual and the oracle corpus take precedence where they
  disagree.
* [reference/](reference/): the PC-1211 instruction and service manuals, the
  CE-122 service manual, the Tandy PC-1 printer manual.
* [tests/](tests/) and [samples/](samples/): BASIC programs. The tests were
  written for the earlier C interpreter and will be converted to display
  transcripts; the samples are real PC-1211 programs.
* [archive/](archive/): the earlier C interpreter and its design documents,
  kept for reference. Build and run its tests from `archive/c-interpreter`.

Hardware details of the Portal: https://github.com/fstark/portal
