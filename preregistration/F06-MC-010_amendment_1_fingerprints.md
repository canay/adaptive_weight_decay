# F06-MC-010, Amendment 1: SHA-256 fingerprints of the amended protocol and code

These values belong to Amendment 1 of the locked experiment protocol F06-MC-010. They were published after the lock of the amendment and
before the new run of Part C, the part that repeats earlier experiments of the project in one software environment. The first run of
Part C had stopped because the Python package adamp 0.3.0, which the earlier experiments used, was missing from the software container.
The amendment adds the files of that package to the code, and the whole of Part C is run again. No method, test, margin, seed or data
set changes. The main experiment (Part A) and Part B keep the protocol 9.2 and the code recorded in
[F06-MC-010_lock_fingerprints.md](F06-MC-010_lock_fingerprints.md); Part A was complete when the amendment was written.

- Change ID: F06-MC-010
- Lock record created: 2026-12-22T10:19:59+03:00
- Protocol version: 9.3

| File | SHA-256 |
|---|---|
| Lock record `LOCK.json` of the amended code (51 files listed) | `b5ee061976696a2b39328a1037205fadeaa922e21e1792efd43a507bf81e7f98` |
| Protocol `F06_MC010_PROTOCOL.md` (version 9.3: version 9.2 with Amendment 1) | `44e684f7657991e6ac3f2272f84a4bc12d5ebad6b73fefae5714e289eacafc54` |
| Code version list (79 files), named by the protocol as a lock input | `6dffc42d573dcb779f1c1eb065bf36e6c3f0d5c6a8c8637fcc7e24066c92e55d` |
| Job file `jobs/partcrun6.slurm` (Part C) | `f8580dfb1b611d1e6e22d31258b6d7a975fe80c52ab0b4e584622c5853178553` |
| Packing tool `tools/pack.py` | `4e2e45e6b4872f1344d933f4d56959a8db2e4a2b9078b54d09f8c09dd911fd46` |
| Package file `vendor/adamp/__init__.py` (adamp 0.3.0) | `de94765eec7fe5cd18cba792977cd15e871137d9495d6f9a09a1c02e62e9bd40` |
| Package file `vendor/adamp/adamp.py` (adamp 0.3.0) | `2f92db86d0d60e3d34457885471b54dff8c927e0f5cb22737ae822f91776806e` |
| Package file `vendor/adamp/sgdp.py` (adamp 0.3.0) | `4747088d915ba72aa8b99da34b987e7c9caf4c74131451636f972fe32de2997d` |
| Package license `vendor/adamp/LICENSE` | `c8782ff21c6915be5f1edadd5f2515cfb1ea07e092338fcff5e1ae569e7f17f8` |

The stored test suite listings, the analysis and comparison programs, the configuration files and the pinned containers named in the
first fingerprint file are unchanged. As before, the files themselves are not part of this repository at this point; any later release
of them can be checked against these digests.
