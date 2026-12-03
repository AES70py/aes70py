
package:
	python3 -mvenv testvenv
	. testvenv/bin/activate && \
        python3 -m pip install --upgrade hatchling && \
        hatchling build && \
        rm -rf testenv
	ls -l dist

clean:
	-rm dist/*

verify: clean test package

.PHONY: test
# Pass LIVE=1 to include the public-device tests and show their output.
test:
	python3 -m venv testvenv
	testvenv/bin/python -m pip install '.[dev]'
	testvenv/bin/python -m pytest tests/ -v $(if $(filter 1,$(LIVE)),-s --aes70-live)

upload_test: package
	python -m pip install --upgrade twine
	python -m twine upload --repository testpypi dist/*

upload:	package
	python3 -m pip install --upgrade twine
	python -m twine upload dist/*

test_install:
	python -m pip install -i https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple aes70py
