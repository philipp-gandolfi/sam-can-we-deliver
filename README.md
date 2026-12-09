# sam-can-we-deliver

[![tests](https://github.com/philipp-gandolfi/sam-can-we-deliver/actions/workflows/tests.yml/badge.svg)](https://github.com/philipp-gandolfi/sam-can-we-deliver/actions/workflows/tests.yml)

**A keyword search returns the notices that use the right words. A small firm needs the ones it can deliver and that still pay after every cost. sam-can-we-deliver ranks synthetic notices by ability to deliver first and by what is left after full cost second, and prints the keyword order next to it.**

Independent open-source project. Not affiliated with or endorsed by GSA or SAM.gov. Not legal or procurement advice; the solicitation itself governs.

Status: `alpha` · Apache 2.0 · Python 3.11–3.13 · standard library at runtime

## Try it in two minutes

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/philipp-gandolfi/sam-can-we-deliver?quickstart=1)

**No install:** open a codespace, wait until the terminal is ready (about two minutes), then run `can-we-deliver demo`. A codespace runs on the free monthly hours of your own GitHub account.

With pip:

```sh
git clone https://github.com/philipp-gandolfi/sam-can-we-deliver
cd sam-can-we-deliver
python3 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
can-we-deliver demo
```

## What you will see

```text
SYNTHETIC data: invented notices and an invented firm; today = 2027-01-10.

Keyword order for machined, aluminum, brackets:
1. SYN-0001   SYNTHETIC Machined aluminum brackets, 4,000 each
2. SYN-0002   SYNTHETIC Machined brackets, aluminum, 400 each
3. SYN-0004   SYNTHETIC Machined aluminum housings, controlled drawings
4. SYN-0005   SYNTHETIC Market research: CNC machined parts capacity
5. SYN-0003   SYNTHETIC Precision turned pins, 2,000 each

Order by ability to deliver, then by what is left after full cost:
1. SYN-0003   left after full cost  $    7,350  SYNTHETIC Precision turned pins, 2,000 each
      - full cost $26,650 against an estimate of $34,000
2. SYN-0002   left after full cost  $    2,150  SYNTHETIC Machined brackets, aluminum, 400 e
      - full cost $15,850 against an estimate of $18,000
3. SYN-0004   left after full cost  $   -6,500  SYNTHETIC Machined aluminum housings, contro
      - full cost $60,500 against an estimate of $54,000
4. SYN-0001   cannot deliver                    SYNTHETIC Machined aluminum brackets, 4,000 
      - delivery to TX, which the firm does not serve
      - 4000 units need 14 weeks, the notice allows 8
5. SYN-0005   cannot deliver                    SYNTHETIC Market research: CNC machined part
      - Sources Sought: answer it if useful, but no award comes from this notice

3 of 5 notices are deliverable for this firm.
```

## The problem

A keyword search ranks notices by words in the title. The notice that matches best can be one the firm cannot deliver: the wrong set-aside, too little time to prepare, a place it does not ship to, a quantity beyond its capacity, or a requirement it cannot meet. And a notice the firm can deliver can still lose money once freight, proposal time and compliance are counted.

## What it does

- A profile in TOML: NAICS codes, set-aside programs, days needed to prepare, cost of a proposal day, weekly capacity, freight per shipment by state, and the one-time cost of requirements the firm is willing to meet.
- Each notice is checked for ability to deliver: NAICS, set-aside, days left against preparation time, delivery state, capacity against the delivery window, notice type and requirements. Every failed check is printed as a reason.
- For deliverable notices, full cost is production (quantity times the firm's unit cost) plus freight, proposal days and compliance. The ranking puts deliverable notices first, then sorts by the published estimate minus full cost.
- The demo prints the keyword order for "machined, aluminum, brackets" next to this order.

`from_notice` reads SAM.gov's notice field names from a JSON file you saved; quantity, delivery window, estimate and requirements come from a small TOML file, because notices state them in attachments.

## Run the checks

```sh
pip install -e ".[test]" ruff==0.16.9 mypy==2.4.1
ruff check . && ruff format --check .
mypy
pytest -q
```

The same checks and the demo command run on Python 3.11 to 3.13 in GitHub Actions ([`tests.yml`](.github/workflows/tests.yml)) and in GitLab CI ([`.gitlab-ci.yml`](.gitlab-ci.yml)), so a copy of this repository on GitLab tests itself the same way.

## Status: alpha

No SAM.gov login, key or download: everything runs on the bundled synthetic files. Notices, the firm, unit costs and estimates are invented. A real bid decision also weighs risk, past performance and price competition, which this example does not model.

## How this was built

Requirements, decision rules and acceptance criteria by Philipp Gandolfi. Implemented with AI coding assistants (Claude, ChatGPT); the model that builds a change never reviews it. Acceptance is based on the tests in this repository.

The review fields this project reports (problem, change, what to check, cost, comparison, review date) follow [progress-test](https://github.com/philipp-gandolfi/progress-test).

## Releases and security

Every release carries the wheel, the source archive, an SBOM and signed build provenance. Verify a download with `gh attestation verify <file> --repo philipp-gandolfi/sam-can-we-deliver`. Report a security problem privately, see [SECURITY.md](SECURITY.md).

## License

Apache 2.0, see [LICENSE](LICENSE).
