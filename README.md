# Serial Number Pattern

An InvenTree plugin that checks each new serial number against a regular expression set on each product.

## How it works

- The pattern is the part parameter **Serial Number Pattern**. The plugin creates the parameter template when it first loads.
- A variant without its own pattern uses its template's pattern, and so on up the variant chain.
- A part with no pattern, on itself or any of its templates, takes any serial number.
- The whole serial number must match the pattern, as Python's `re.fullmatch` does, so `^` and `$` are not needed. With `CS3-\d{5}`, CS3-12345 is accepted and CS3-123456 is refused.
- A refused serial number shows a message naming the pattern and the part that holds it.
- A pattern that is not a valid regular expression is refused when it is entered. One stored before the plugin was active is logged as an error, and serial numbers on that part are accepted.

## Install

Add this line to the server's `plugins.txt`, at a version tag:

    inventree-serial-pattern @ git+https://github.com/hgmelectronics/inventree-serial-pattern@v0.1.0

Restart the server and worker, then activate **Serial Number Pattern** under Admin > Plugins.

## License

MIT. See LICENSE.
