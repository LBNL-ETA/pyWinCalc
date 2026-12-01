import pywincalc

# This example uses a constructed product as a layer of a glazing system.
#
# The product is the pane of compound_product_pane_thickness.py: CLEAR_3.DAT at 6 mm.

clear_3: pywincalc.ProductData = pywincalc.parse_optics_file("products/CLEAR_3.DAT")
glass: pywincalc.Monolithic = pywincalc.deconstruct_monolithic(product=clear_3).value
surface: pywincalc.Interface = pywincalc.uncoated_interface(substrate=glass)
thicker_pane: pywincalc.ExternalProperties = surface.append(
    bulk=glass.bulk.at_thickness(new_thickness=0.006).value, part=surface).external_properties()

# wavelength_data gives the spectra in the form of a layer. The other data of the layer are not
# results of the construction and are stated here. The emissivities and the infrared
# transmittance are those of the measured pane, because its two surfaces did not change.
optical: pywincalc.ProductDataOpticalNBand = pywincalc.ProductDataOpticalNBand(
    material_type=pywincalc.MaterialType.MONOLITHIC,
    thickness_meters=0.006,
    wavelength_data=pywincalc.wavelength_data(properties=thicker_pane),
    coated_side=pywincalc.CoatedSide.NEITHER,
    ir_transmittance_front=clear_3.ir_transmittance,
    ir_transmittance_back=clear_3.ir_transmittance,
    emissivity_front=clear_3.emissivity_front,
    emissivity_back=clear_3.emissivity_back)
thermal: pywincalc.ProductDataThermal = pywincalc.ProductDataThermal(
    conductivity=clear_3.conductivity, thickness_meters=0.006, flipped=False)
layer: pywincalc.ProductDataOpticalAndThermal = pywincalc.ProductDataOpticalAndThermal(
    optical, thermal)

glazing_system = pywincalc.GlazingSystem(solid_layers=[layer])
print("U-value for a single-layer system with the pane at 6 mm: {v}".format(
    v=glazing_system.u()))
