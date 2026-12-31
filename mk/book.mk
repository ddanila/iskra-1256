.PHONY: book-ocr
book-ocr:
	$(PYTHON) -m tools.book_inventory

.PHONY: book book-check book-test book-html book-pdf book-card book-translation
book: book-test book-translation book-pdf book-card
book-test: functional workload-catalog
	$(PYTHON) -m tools.book test

book-check book-translation book-card book-pdf: workload-catalog
	$(PYTHON) -m tools.book $(@:book-%=%)

book-check book-pdf: build/bosgi/reference

book-html: book-check

test: book-check book-test circuit-library-tools

# Optional publication step. Ordinary builds stay independent of DAC.
BOOK_DEST ?= ../dac/public/iskra-1256/book
.PHONY: book-export
book-export: book
	$(PYTHON) -m tools.book edition "$(BOOK_DEST)"
	mkdir -p "$(BOOK_DEST)"
	cp build/book/iskra-p7-ru.html build/book/iskra-p7-ru.pdf build/book/iskra-p7-card-ru.pdf "$(BOOK_DEST)/"

# The layout lessons compare the reference machine and the circuit.
.PHONY: docs-test
docs-test: functional trainer asm-test book-check book-test book-translation circuit-library-tools
	set -e; for suite in book docs_check research_status behavior isa_manual; do \
		$(PYTHON) -m unittest discover -s tests -p "test_$$suite.py"; \
	done
