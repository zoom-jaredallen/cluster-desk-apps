PYTHON ?= python3
.PHONY: validate render qualify verify-catalog

validate:
	$(PYTHON) -B scripts/helm_intake.py
	$(PYTHON) -B scripts/native_trials.py
	$(PYTHON) -B scripts/app_status.py
	$(PYTHON) -B scripts/lab_matrix.py
	$(PYTHON) -B scripts/compatibility.py
	$(PYTHON) -B scripts/candidates.py
	$(PYTHON) -B scripts/screening.py
	$(PYTHON) -B scripts/review.py
	$(PYTHON) -B -m unittest discover -s scripts

render: validate
	@test -n "$(KIT)" && test -d "$(ARCHIVES)" || { echo "Provide KIT and ARCHIVES"; exit 2; }
	$(PYTHON) -B scripts/fixtures.py --kit "$(KIT)" --archives "$(ARCHIVES)"
	$(PYTHON) -B scripts/review.py --archives "$(ARCHIVES)"

# Consume detached results from isolated native targets. This repository
# cannot create a namespace, issue an approval or publish a package.
qualify: validate
	@test -n "$(EVIDENCE)" && test -n "$(PUBLIC_KEY)" && test -n "$(HOST)" && test -n "$(POLICY)" || { echo "See QUALIFICATION.md for the required evidence inputs"; exit 2; }
	$(PYTHON) -B scripts/screening.py --evidence "$(EVIDENCE)" --public-key "$(PUBLIC_KEY)" --host "$(HOST)" --policy "$(POLICY)"

verify-catalog: qualify
	$(PYTHON) -B scripts/screening.py --require-qualified --evidence "$(EVIDENCE)" --public-key "$(PUBLIC_KEY)" --host "$(HOST)" --policy "$(POLICY)"
