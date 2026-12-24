# Serial Number Pattern

An InvenTree plugin that checks each new serial number against a regular expression set on each product.

## How it works

- The pattern is the part parameter **Serial Number Pattern**. The plugin creates the parameter template when it first loads.
- A variant without its own pattern uses its template's pattern, and so on up the variant chain.
- A part with no pattern, on itself or any of its templates, takes any serial number.
- The whole serial number must match the pattern, as Python's `re.fullmatch` does, so `^` and `$` are not needed. With `CS3-\d{5}`, CS3-12345 is accepted and CS3-123456 is refused.
- When a unit is added with a serial number that does not match, InvenTree refuses it with its own message, "The following serial numbers already exist or are invalid", and the list of numbers. When the serial number of an existing unit is changed to one that does not match, the message names the pattern and the part that holds it.
- A unit that keeps its serial number is not checked again. After a part's pattern changes, its older units can still be edited and converted to a variant.
- A pattern that is not a valid regular expression is refused when it is entered. One stored before the plugin was active is logged as an error, and serial numbers on that part are accepted.

## Install

Add this line to the server's `plugins.txt`, at a version tag:

    inventree-serial-pattern @ git+https://github.com/hgmelectronics/inventree-serial-pattern@v0.1.1

Restart the server and worker, then activate **Serial Number Pattern** under Admin > Plugins.

## Tests

The tests are in `tests/`. They need an InvenTree 1.7.6 source tree with this plugin installed. From `src/backend/InvenTree`, with `INVENTREE_PLUGINS_ENABLED`, `INVENTREE_PLUGIN_TESTING` and `INVENTREE_PLUGIN_TESTING_SETUP` set to `True`, and this repository on `PYTHONPATH`:

    python manage.py test --testrunner=django.test.runner.DiscoverRunner tests.test_serial_pattern

## License

MIT. See LICENSE.
