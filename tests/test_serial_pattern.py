"""Tests for the Serial Number Pattern plugin, through InvenTree's web API."""

from django.urls import reverse

from common.models import InvenTreeSetting, Parameter
from InvenTree.unit_test import InvenTreeAPITestCase
from part.models import Part
from plugin import registry
from stock.models import StockItem

from inventree_serial_pattern.plugin import pattern_template


class SerialPatternTests(InvenTreeAPITestCase):
    superuser = True

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # The plugin tables do not exist yet when the test process starts.
        registry.reload_plugins(full_reload=True, force_reload=True, collect=True)

    def setUp(self):
        super().setUp()
        registry.set_plugin_state('serial-pattern', True)
        self.assertIsNotNone(registry.get_plugin('serial-pattern', active=True))

        self.template = Part.objects.create(
            name='Controller', description='Template', is_template=True, trackable=True
        )
        self.variant = Part.objects.create(
            name='Controller A', description='Variant', variant_of=self.template, trackable=True
        )
        self.plain = Part.objects.create(
            name='Plain', description='No pattern', trackable=True
        )
        self.set_pattern(self.template, r'CS3-\d{5}')

    def set_pattern(self, part, pattern):
        part.parameters_list.filter(template=pattern_template(create=True)).delete()
        # bulk_create stores the pattern without validating it, as for one
        # stored before the plugin was active.
        from django.contrib.contenttypes.models import ContentType

        Parameter.objects.bulk_create([
            Parameter(
                model_type=ContentType.objects.get_for_model(Part),
                model_id=part.pk,
                template=pattern_template(create=True),
                data=pattern,
            )
        ])

    def add(self, part, serial, code=201):
        return self.post(
            reverse('api-stock-list'),
            {'part': part.pk, 'quantity': 1, 'serial_numbers': serial},
            expected_code=code,
        )

    def unit(self, part, serial):
        self.add(part, serial)
        return StockItem.objects.get(part=part, serial=serial)

    def edit(self, item, code=200, **data):
        return self.patch(
            reverse('api-stock-detail', kwargs={'pk': item.pk}), data, expected_code=code
        )

    def test_new_units(self):
        self.add(self.template, 'CS3-00001')
        self.add(self.variant, 'CS3-00002')
        for serial in ('CS3-123456', 'cs3-00003', 'XCS3-00003'):
            response = self.add(self.variant, serial, code=400)
            self.assertIn('invalid', str(response.data))
        self.assertEqual(StockItem.objects.filter(part=self.variant).count(), 1)

    def test_no_pattern_takes_any_serial(self):
        self.add(self.plain, 'anything-1')

    def test_variant_pattern_wins(self):
        self.set_pattern(self.variant, r'\d{9}')
        self.add(self.variant, '000203000')
        self.add(self.variant, 'CS3-00001', code=400)

    def test_edit_after_pattern_changes(self):
        item = self.unit(self.variant, 'CS3-00001')
        self.set_pattern(self.template, r'NEW-\d{5}')
        self.edit(item, packaging='Box')
        self.edit(item, serial='CS3-00001', batch='B1')
        item.refresh_from_db()
        self.assertEqual((item.packaging, item.batch), ('Box', 'B1'))
        # New units follow the new pattern.
        self.add(self.variant, 'CS3-00002', code=400)
        self.add(self.variant, 'NEW-00002')

    def test_convert_after_pattern_changes(self):
        item = self.unit(self.template, 'CS3-00001')
        self.set_pattern(self.template, r'NEW-\d{5}')
        self.post(
            reverse('api-stock-item-convert', kwargs={'pk': item.pk}),
            {'part': self.variant.pk},
            expected_code=201,
        )
        item.refresh_from_db()
        self.assertEqual(item.part, self.variant)

    def test_changed_serial_is_checked(self):
        InvenTreeSetting.set_setting('STOCK_ALLOW_EDIT_SERIAL', True, None)
        item = self.unit(self.variant, 'CS3-00001')
        response = self.edit(item, code=400, serial='CS3-1')
        self.assertIn('CS3-\\d{5}', response.data['serial'][0])
        self.assertIn(self.template.full_name, response.data['serial'][0])
        self.edit(item, serial='CS3-00009')

    def test_duplicates_still_refused(self):
        self.add(self.variant, 'CS3-00001')
        self.add(self.variant, 'CS3-00001', code=400)

    def test_stored_invalid_pattern_accepts(self):
        self.set_pattern(self.template, 'CS3-(')
        self.add(self.variant, 'anything-1')

    def test_invalid_pattern_refused_on_entry(self):
        parameter = self.template.parameters_list.get(template=pattern_template())
        url = reverse('api-parameter-detail', kwargs={'pk': parameter.pk})
        self.patch(url, {'data': 'CS3-('}, expected_code=400)
        self.patch(url, {'data': r'CS4-\d{5}'}, expected_code=200)
