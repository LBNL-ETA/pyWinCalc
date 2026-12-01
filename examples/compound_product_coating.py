import pywincalc

# This example takes the coating from a measured coated pane and calculates the coated pane at
# another thickness of the glass.
#
# LOW-E_5.LOF is a coated pane. Its header names the uncoated pane it was made from
# (Substrate Filename: CLEAR5.LOF) and the side that carries the coating (Coated Side: Front).

clear_file: pywincalc.ProductData = pywincalc.parse_optics_file("products/CLEAR5.LOF")
coated_file: pywincalc.ProductData = pywincalc.parse_optics_file("products/LOW-E_5.LOF")

# The two files are not measured at the same wavelengths. All products of one calculation must
# be given at the same wavelengths.
clear: pywincalc.ExternalProperties
coated: pywincalc.ExternalProperties
clear, coated = pywincalc.at_common_wavelengths(
    products=[pywincalc.external_properties(product=clear_file),
              pywincalc.external_properties(product=coated_file)])

# The glass under the coating is known from the uncoated pane.
glass: pywincalc.Monolithic = clear.deconstruct_monolithic(
    thickness=pywincalc.thickness_meters(product=clear_file)).value

# The coating is an Interface. Its front side faces the air and its back side faces the glass,
# because the coating lies on the front side of the pane.
coating: pywincalc.Interface = coated.deconstruct_coating(
    substrate=glass, coated_side=pywincalc.Side.Front).value

# The coated pane with the glass at 3 mm: the coating, then the glass together with the bare
# surface behind it.
bare_surface: pywincalc.Interface = pywincalc.uncoated_interface(substrate=glass)
thinner_coated_pane: pywincalc.ExternalProperties = coating.append(
    bulk=glass.bulk.at_thickness(new_thickness=0.003).value, part=bare_surface).external_properties()

wavelengths: list[float] = thinner_coated_pane.Tf.wavelengths()
index: int = wavelengths.index(0.55)
print("Transmittance at 0.55 micron of the measured coated pane: {v:.4f}".format(
    v=coated.Tf.values()[index]))
print("Transmittance at 0.55 micron of the coated pane at 3 mm:  {v:.4f}".format(
    v=thinner_coated_pane.Tf.values()[index]))
