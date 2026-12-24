"""Serial Number Pattern plugin for InvenTree.

Checks each new serial number against a regular expression held in the part
parameter "Serial Number Pattern". A variant without its own pattern uses its
template's pattern. A part with no pattern takes any serial number. The whole
serial number must match. A unit that keeps its serial number is not checked
again, so it can still be edited after its part's pattern changes. It changes
no InvenTree code.
"""

import logging
import re

from django.core.exceptions import ValidationError

from plugin import InvenTreePlugin
from plugin.mixins import ValidationMixin

logger = logging.getLogger('inventree')

PARAMETER_NAME = 'Serial Number Pattern'
PARAMETER_DESCRIPTION = (
    'Regular expression that every serial number of this part, and of its '
    'variants without their own pattern, must match in full'
)


def pattern_template(create=False):
    """Return the "Serial Number Pattern" parameter template, or None."""
    from common.models import ParameterTemplate

    template = ParameterTemplate.objects.filter(name=PARAMETER_NAME).first()
    if template is None and create:
        template = ParameterTemplate.objects.create(
            name=PARAMETER_NAME, description=PARAMETER_DESCRIPTION
        )
    return template


def part_pattern(part, template):
    """Return (pattern, part that holds it) for a part, or (None, None).

    The part's own pattern wins; otherwise the nearest template up the
    variant chain that has one.
    """
    seen = set()
    while part is not None and part.pk not in seen:
        seen.add(part.pk)
        value = (
            part.parameters_list.filter(template=template)
            .values_list('data', flat=True)
            .first()
        )
        if value and value.strip():
            return value.strip(), part
        part = part.variant_of
    return None, None


def keeps_serial(stock_item, serial):
    """Return True if this is a saved unit whose serial number is not changing."""
    if stock_item is None or not stock_item.pk:
        return False
    from stock.models import StockItem

    saved = (
        StockItem.objects.filter(pk=stock_item.pk)
        .values_list('serial', flat=True)
        .first()
    )
    return bool(saved) and saved.strip() == serial


class SerialPatternPlugin(ValidationMixin, InvenTreePlugin):
    NAME = 'SerialPattern'
    SLUG = 'serial-pattern'
    TITLE = 'Serial Number Pattern'
    DESCRIPTION = 'Checks serial numbers against a regular expression set on each product'
    VERSION = '0.1.1'
    AUTHOR = 'HGM Automotive Electronics'

    def __init__(self):
        super().__init__()
        try:
            pattern_template(create=True)
        except Exception:
            # The database may not be ready yet, for example during migrations.
            pass

    def validate_serial_number(self, serial, part, stock_item=None, **kwargs):
        if keeps_serial(stock_item, serial):
            return None
        template = pattern_template()
        if template is None:
            return None
        pattern, holder = part_pattern(part, template)
        if pattern is None:
            return None
        try:
            matched = re.fullmatch(pattern, serial) is not None
        except re.error as exc:
            logger.error(
                'Serial Number Pattern on part %s is not a valid regular expression (%s); serial %s accepted',
                holder.pk, exc, serial,
            )
            return None
        if not matched:
            raise ValidationError(
                f'Serial number "{serial}" does not match the pattern {pattern} set on {holder.full_name}'
            )
        return None

    def validate_parameter(self, parameter, data):
        if parameter.template.name != PARAMETER_NAME:
            return None
        try:
            re.compile(data or '')
        except re.error as exc:
            raise ValidationError(f'Not a valid regular expression: {exc}')
        return None
