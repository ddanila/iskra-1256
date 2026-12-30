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

test: book-check book-test
