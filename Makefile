# MORPH runs under Linux/WSL. Input variables are passed through the environment.
.DEFAULT_GOAL := help
PYTHON ?= python3
export RUN BASE TARGET TAG FROM TO RELEASE_ID
STAGES := rtl syn gls floorplan pdn placement cts routing antenna rcx sta postlayout gds drc lvs pictures frame
ACTIONS := check run status qor compare resume release audit clean $(STAGES)
.PHONY: help $(ACTIONS)
help:
	@echo 'make qor [RUN=id]     Generate plain-text reports; make verify-reports checks saved evidence'
	@printf '%s\n' 'make check | run [TAG=note] | status | qor | compare BASE=id TARGET=id' \
	 'make run FROM=placement TO=sta BASE=id | resume RUN=id' \
	 'make release RUN=id RELEASE_ID=new_id | audit RUN=id RELEASE_ID=new_id' \
	 'make clean RUN=id (managed runs only)' 'Stage targets build prerequisites: $(STAGES)'
$(ACTIONS):
	@$(PYTHON) -B scripts/common/run.py $@

.PHONY: text verify-reports
text: qor
verify-reports:
	@$(PYTHON) -B reports/text_reports.py
