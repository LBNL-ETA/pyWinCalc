import pywincalc

# This example constructs a laminate of two measured panes and an interlayer.
#
# From the front to the back the laminate is: surface, glass, interlayer, glass, surface.

clear_3: pywincalc.ProductData = pywincalc.parse_optics_file("products/CLEAR_3.DAT")
glass: pywincalc.Monolithic = pywincalc.deconstruct_monolithic(product=clear_3).value
surface: pywincalc.Interface = pywincalc.uncoated_interface(substrate=glass)

# The interlayer is a bulk layer. Its internal transmittance is the part of the light that
# passes through the layer once without being absorbed. It is normally the result of
# deconstruct_interlayer, called on a measured laminate. The values here are for example
# purposes only: an interlayer that transmits 0.98 at every wavelength.
wavelengths: list[float] = glass.bulk.tau.wavelengths()
interlayer: pywincalc.Bulk = pywincalc.Bulk(
    tau=pywincalc.Series(wavelengths=wavelengths, values=[0.98] * len(wavelengths)),
    thickness=0.00076,
    medium=pywincalc.Medium.PVB)

# append with a bulk layer alone is used where glass and interlayer meet: nothing is reflected
# between them.
laminate: pywincalc.ExternalProperties = (
    surface
    .append(bulk=glass.bulk)
    .append(bulk=interlayer)
    .append(bulk=glass.bulk, part=surface)
    .external_properties())

index: int = wavelengths.index(0.55)
print("Transmittance at 0.55 micron of the laminate: {v:.4f}".format(
    v=laminate.Tf.values()[index]))
