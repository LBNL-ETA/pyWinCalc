"""
Unit tests for the compound product bindings (src/bindings/compound_product_bindings.cpp):
the way from a parsed product to external properties, deconstruction, construction with an
Assembly, and the way back to a layer of a glazing system.
"""
import pytest

import pywincalc


TOL = 1e-9

WAVELENGTHS = [0.5, 0.6]


def series(values: list[float]) -> pywincalc.Series:
    return pywincalc.Series(wavelengths=WAVELENGTHS, values=values)


@pytest.fixture(scope="module")
def clear_3(products_dir) -> pywincalc.ProductData:
    return pywincalc.parse_optics_file(str(products_dir / "CLEAR_3.DAT"))


@pytest.fixture(scope="module")
def laminate(products_dir) -> pywincalc.ProductData:
    return pywincalc.parse_optics_file(str(products_dir / "OpticsNanometers.txt"))


def test_series_holds_wavelengths_and_values():
    tau = series(values=[0.9, 0.8])

    assert len(tau) == 2
    assert tau.wavelengths() == WAVELENGTHS
    assert tau.values() == [0.9, 0.8]


def test_series_rejects_different_lengths():
    with pytest.raises(ValueError):
        pywincalc.Series(wavelengths=[0.5, 0.6], values=[0.9])


# Input:  CLEAR_3.DAT, wavelengths in microns, 111 rows
#         first row  0.300  0.0020  0.0470  0.0480
def test_external_properties_of_a_file_in_microns(clear_3):
    measured = pywincalc.external_properties(product=clear_3)

    assert len(measured.Tf) == 111
    assert measured.Tf.wavelengths()[0] == pytest.approx(0.300, abs=TOL)
    assert measured.Tf.values()[0] == pytest.approx(0.0020, abs=TOL)
    assert measured.Tb.values()[0] == pytest.approx(0.0020, abs=TOL)
    assert measured.Rf.values()[0] == pytest.approx(0.0470, abs=TOL)
    assert measured.Rb.values()[0] == pytest.approx(0.0480, abs=TOL)


# Input:  OpticsNanometers.txt, row  595.000  0.3300  0.0900  0.1100
# Output: wavelength 0.595 micron with the same values
def test_external_properties_of_a_file_in_nanometers(laminate):
    measured = pywincalc.external_properties(product=laminate)

    assert len(measured.Tf) == 441
    assert measured.Tf.wavelengths()[59] == pytest.approx(0.595, abs=TOL)
    assert measured.Tf.values()[59] == pytest.approx(0.3300, abs=TOL)
    assert measured.Rf.values()[59] == pytest.approx(0.0900, abs=TOL)
    assert measured.Rb.values()[59] == pytest.approx(0.1100, abs=TOL)


def test_thickness_in_meters(clear_3, laminate):
    assert pywincalc.thickness_meters(product=clear_3) == pytest.approx(0.003048, abs=TOL)
    assert pywincalc.thickness_meters(product=laminate) == pytest.approx(0.0041, abs=TOL)


# Input:  CLEAR_3.DAT, thickness 3.048 mm
# Output: the same glass as the member function gives for the spectra and the thickness of the
#         file; the glass holds the thickness 0.003048 m
def test_deconstruct_monolithic_of_a_product(clear_3):
    from_product = pywincalc.deconstruct_monolithic(product=clear_3)
    from_spectra = pywincalc.external_properties(product=clear_3).deconstruct_monolithic(
        thickness=0.003048)

    assert from_product.value.bulk.thickness == pytest.approx(0.003048, abs=TOL)
    assert from_product.value.bulk.tau.values() == from_spectra.value.bulk.tau.values()
    assert (from_product.value.surface_reflectance.values()
            == from_spectra.value.surface_reflectance.values())


# Input:  CLEAR_3.DAT (111 wavelengths) and OpticsNanometers.txt (441 wavelengths, every 5 nm)
# Output: both at the same 441 wavelengths; CLEAR_3.DAT at 0.795 micron is the mean of its
#         rows 0.790 (0.8120) and 0.800 (0.8080)
def test_products_at_common_wavelengths(clear_3, laminate):
    clear, other = pywincalc.at_common_wavelengths(
        products=[pywincalc.external_properties(product=clear_3),
                  pywincalc.external_properties(product=laminate)])

    assert len(clear.Tf) == 441
    assert clear.Tf.wavelengths() == other.Tf.wavelengths()
    assert clear.Tf.wavelengths()[99] == pytest.approx(0.795, abs=TOL)
    assert clear.Tf.values()[99] == pytest.approx(0.8100, abs=TOL)
    assert other.Tf.values()[59] == pytest.approx(0.3300, abs=TOL)


# Input:  pane with T = 0.80, R = 0.08 at both wavelengths, both sides equal
# Output: a surface and a glass that give T = 0.80, R = 0.08 again when the pane is constructed
def test_deconstruct_monolithic_and_construct_again():
    measured = pywincalc.ExternalProperties(Tf=series([0.80, 0.80]), Tb=series([0.80, 0.80]),
                                            Rf=series([0.08, 0.08]), Rb=series([0.08, 0.08]))

    result = measured.deconstruct_monolithic(thickness=0.003)
    glass = result.value
    surface = pywincalc.uncoated_interface(substrate=glass)
    constructed = surface.append(bulk=glass.bulk, part=surface).external_properties()

    assert result.diagnostics == []
    assert glass.bulk.thickness == pytest.approx(0.003, abs=TOL)
    assert glass.bulk.medium == pywincalc.Medium.Glass
    assert constructed.Tf.values() == pytest.approx([0.80, 0.80], abs=TOL)
    assert constructed.Rf.values() == pytest.approx([0.08, 0.08], abs=TOL)
    assert constructed.Rb.values() == pytest.approx([0.08, 0.08], abs=TOL)


# `append` on an Interface is the same as `Assembly(interface).append(...)`.
def test_append_on_a_part_equals_append_on_an_assembly():
    measured = pywincalc.ExternalProperties(Tf=series([0.80, 0.80]), Tb=series([0.80, 0.80]),
                                            Rf=series([0.08, 0.08]), Rb=series([0.08, 0.08]))
    glass = measured.deconstruct_monolithic(thickness=0.003).value
    surface = pywincalc.uncoated_interface(substrate=glass)

    short = surface.append(bulk=glass.bulk, part=surface)
    full = pywincalc.Assembly(front_part=surface).append(bulk=glass.bulk, part=surface)

    assert len(short.segments()) == 1
    assert short.external_properties().Tf.values() == full.external_properties().Tf.values()


# A bulk layer that is appended alone is followed by an interface without reflection.
# Two panes in contact are then one pane of the double thickness.
def test_append_of_a_bulk_layer_alone():
    measured = pywincalc.ExternalProperties(Tf=series([0.80, 0.80]), Tb=series([0.80, 0.80]),
                                            Rf=series([0.08, 0.08]), Rb=series([0.08, 0.08]))
    glass = measured.deconstruct_monolithic(thickness=0.003).value
    surface = pywincalc.uncoated_interface(substrate=glass)

    two_panes = surface.append(bulk=glass.bulk).append(bulk=glass.bulk, part=surface)
    thick_pane = surface.append(
        bulk=glass.bulk.at_thickness(new_thickness=0.006).value, part=surface)

    assert len(two_panes.segments()) == 2
    assert two_panes.external_properties().Tf.values() == pytest.approx(
        thick_pane.external_properties().Tf.values(), abs=1e-12)
    assert two_panes.external_properties().Rf.values() == pytest.approx(
        thick_pane.external_properties().Rf.values(), abs=1e-12)


# Input:  pane with T = 0.80, R = 0.08; the same pane with a coating measured with T = 0.85,
#         more than the uncoated pane transmits
# Output: the transmittance of the coating is limited to 1 and the warning of the coating case
#         is given at both wavelengths
def test_unphysical_coating_has_its_own_warning():
    uncoated = pywincalc.ExternalProperties(Tf=series([0.80, 0.80]), Tb=series([0.80, 0.80]),
                                            Rf=series([0.08, 0.08]), Rb=series([0.08, 0.08]))
    coated = pywincalc.ExternalProperties(Tf=series([0.85, 0.85]), Tb=series([0.85, 0.85]),
                                          Rf=series([0.08, 0.08]), Rb=series([0.08, 0.08]))
    glass = uncoated.deconstruct_monolithic(thickness=0.003).value

    result = coated.deconstruct_coating(substrate=glass, coated_side=pywincalc.Side.Back)

    assert result.value.front.t.values() == pytest.approx([1.0, 1.0], abs=TOL)
    assert [diagnostic.warning for diagnostic in result.diagnostics] == [
        pywincalc.DeconstructionWarning.UnphysicalCoatingClamped] * 2


# Input:  bulk layer with tau = 0.9 and 0.8 at the thickness 3
# Output: at the thickness 6 tau is squared: 0.81 and 0.64
def test_bulk_at_another_thickness():
    bulk = pywincalc.Bulk(tau=series([0.9, 0.8]), thickness=3.0)

    thicker = bulk.at_thickness(new_thickness=6.0).value

    assert thicker.thickness == pytest.approx(6.0, abs=TOL)
    assert thicker.tau.values() == pytest.approx([0.81, 0.64], abs=TOL)
    assert bulk.tau.values() == [0.9, 0.8]


# A reduction of the thickness is not reliable where the layer absorbs strongly.
# Input:  bulk layer with tau = 0.9 and 0.3 at the thickness 6
# Output: at the thickness 3 one warning, at the wavelength with tau = 0.3 (below the limit
#         0.328); at the thickness 12 no warning
def test_reduction_of_thickness_warns_where_the_layer_absorbs_strongly():
    bulk = pywincalc.Bulk(tau=series([0.9, 0.3]), thickness=6.0)

    thinner = bulk.at_thickness(new_thickness=3.0)
    thicker = bulk.at_thickness(new_thickness=12.0)

    assert [diagnostic.wavelength for diagnostic in thinner.diagnostics] == [0.6]
    assert thinner.diagnostics[0].warning == (
        pywincalc.DeconstructionWarning.InsensitiveThicknessReduction)
    assert thicker.diagnostics == []


def test_every_warning_has_a_message_and_a_severity():
    for warning in pywincalc.DeconstructionWarning.__members__.values():
        assert pywincalc.warning_message(warning=warning) != ""
        assert pywincalc.warning_severity(warning=warning) in (
            pywincalc.WarningSeverity.Warning, pywincalc.WarningSeverity.Severe)


# Input:  the coated pane of the test above: a coating that is limited to the range 0 to 1 at
#         both wavelengths
# Output: two severe entries of one warning, and the text of this warning
def test_summary_of_the_warnings_of_a_calculation():
    uncoated = pywincalc.ExternalProperties(Tf=series([0.80, 0.80]), Tb=series([0.80, 0.80]),
                                            Rf=series([0.08, 0.08]), Rb=series([0.08, 0.08]))
    coated = pywincalc.ExternalProperties(Tf=series([0.85, 0.85]), Tb=series([0.85, 0.85]),
                                          Rf=series([0.08, 0.08]), Rb=series([0.08, 0.08]))
    glass = uncoated.deconstruct_monolithic(thickness=0.003).value
    result = coated.deconstruct_coating(substrate=glass, coated_side=pywincalc.Side.Back)

    summary = pywincalc.warning_summary(diagnostics=result.diagnostics)

    assert summary.warnings == 0
    assert summary.severe == 2
    assert len(summary.counts) == 1
    assert summary.counts[0].warning == pywincalc.DeconstructionWarning.UnphysicalCoatingClamped
    assert summary.counts[0].wavelengths == 2
    assert summary.recommendation == "The calculation gave a few warnings."
    assert pywincalc.warning_message(warning=summary.counts[0].warning) == (
        "The calculated properties of the coating are outside the range from 0 to 1 at this "
        "wavelength. They were limited to this range.")


def test_interface_between_other_media_is_refused():
    glass = pywincalc.Bulk(tau=series([0.9, 0.9]), thickness=3.0, medium=pywincalc.Medium.Glass)
    air_to_pvb = pywincalc.non_reflecting_interface(wavelengths=WAVELENGTHS,
                                                    front_medium=pywincalc.Medium.Air,
                                                    back_medium=pywincalc.Medium.PVB)
    surface = pywincalc.non_reflecting_interface(wavelengths=WAVELENGTHS,
                                                 front_medium=pywincalc.Medium.Air,
                                                 back_medium=pywincalc.Medium.Glass)

    with pytest.raises(RuntimeError):
        surface.append(bulk=glass, part=air_to_pvb)


# The whole way: a measured pane is read from a file, taken apart, put together again and used
# as a layer of a glazing system. The two reflectances of the file differ by up to 0.001 and
# the deconstruction uses their average, which is why the tolerance is not smaller.
def test_constructed_pane_in_a_glazing_system(clear_3):
    glass = pywincalc.deconstruct_monolithic(product=clear_3).value
    thickness = glass.bulk.thickness
    surface = pywincalc.uncoated_interface(substrate=glass)
    constructed = surface.append(bulk=glass.bulk, part=surface).external_properties()

    measured_layer = pywincalc.convert_to_solid_layer(clear_3)
    optical = pywincalc.ProductDataOpticalNBand(
        material_type=pywincalc.MaterialType.MONOLITHIC,
        thickness_meters=thickness,
        wavelength_data=pywincalc.wavelength_data(properties=constructed),
        coated_side=pywincalc.CoatedSide.NEITHER,
        ir_transmittance_front=clear_3.ir_transmittance,
        ir_transmittance_back=clear_3.ir_transmittance,
        emissivity_front=clear_3.emissivity_front,
        emissivity_back=clear_3.emissivity_back)
    constructed_layer = pywincalc.ProductDataOpticalAndThermal(optical, measured_layer.thermal_data)

    def visible_transmittance(layer) -> float:
        system = pywincalc.GlazingSystem(solid_layers=[layer])
        results = system.optical_method_results("PHOTOPIC")
        return results.system_results.front.transmittance.direct_direct

    assert visible_transmittance(constructed_layer) == pytest.approx(
        visible_transmittance(measured_layer), abs=1e-4)
