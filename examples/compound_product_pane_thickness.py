import pywincalc

# This example calculates a measured uncoated pane at another thickness.
#
# The pane is deconstructed into its two components: the surface (the same on both sides) and
# the glass. The glass is changed to the new thickness and the pane is constructed again.

clear_3: pywincalc.ProductData = pywincalc.parse_optics_file("products/CLEAR_3.DAT")

# deconstruct_monolithic takes the measured properties and the thickness from the product.
# The result holds the value and a list of warnings, one for every wavelength at which the
# measurement holds too little information.
glass: pywincalc.Monolithic = pywincalc.deconstruct_monolithic(product=clear_3).value
surface: pywincalc.Interface = pywincalc.uncoated_interface(substrate=glass)

# A product is constructed from the front to the back: the front surface, then the glass
# together with the surface behind it. The thickness is in meters.
thicker_pane: pywincalc.ExternalProperties = surface.append(
    bulk=glass.bulk.at_thickness(new_thickness=0.006).value, part=surface).external_properties()

# The result has four spectra: Tf and Tb (transmittance from the front and from the back),
# Rf and Rb (reflectance of the front and of the back side). Wavelengths are in microns.
wavelengths: list[float] = thicker_pane.Tf.wavelengths()
index: int = wavelengths.index(0.55)
print("Transmittance at 0.55 micron of the pane at 6 mm: {v:.4f}".format(
    v=thicker_pane.Tf.values()[index]))
