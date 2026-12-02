#include "compound_product_bindings.h"

#include <stdexcept>
#include <string>
#include <vector>

#include <pybind11/stl.h>
#include <wincalc/wincalc.h>

// Compound products (Windows-CalcEngine module CompoundProduct): a product is taken apart into
// interfaces and bulk layers (deconstruction) and products are put together from them
// (construction). The types and functions of the engine are bound as they are. The four
// functions of WinCalc (src/compound_product.h) lead from a parsed product to these types and
// back to the wavelength data of a layer.

namespace
{
    using CompoundProduct::Assembly;
    using CompoundProduct::Bulk;
    using CompoundProduct::ExternalProperties;
    using CompoundProduct::Interface;
    using CompoundProduct::InterfaceSide;
    using CompoundProduct::Medium;
    using CompoundProduct::Monolithic;
    using CompoundProduct::ReflectanceChoice;
    using CompoundProduct::Tolerances;
    using FenestrationCommon::CSeries;
    using FenestrationCommon::Side;

    CSeries series(const std::vector<double> & wavelengths, const std::vector<double> & values)
    {
        if(wavelengths.size() != values.size())
        {
            throw std::invalid_argument("Series: wavelengths and values must have the same length.");
        }
        CSeries result;
        for(size_t index = 0; index < wavelengths.size(); ++index)
        {
            result.addProperty(wavelengths[index], values[index]);
        }
        return result;
    }

    void register_series(py::module & mod)
    {
        py::class_<CSeries>(mod, "Series")
          .def(py::init(&series), py::arg("wavelengths"), py::arg("values"))
          .def("wavelengths", &CSeries::getXArray)
          .def("values", &CSeries::getYArray)
          .def("__len__", &CSeries::size);
    }

    void register_enumerations(py::module & mod)
    {
        using CompoundProduct::Warning;
        py::enum_<Warning>(mod, "DeconstructionWarning")
          .value("OpaqueLayer", Warning::OpaqueLayer)
          .value("OpaquePane", Warning::OpaquePane)
          .value("OpaqueSubstrate", Warning::OpaqueSubstrate)
          .value("OpaqueLaminate", Warning::OpaqueLaminate)
          .value("OpaqueLaminateLayer", Warning::OpaqueLaminateLayer)
          .value("OpaqueThickLayer", Warning::OpaqueThickLayer)
          .value("NoData", Warning::NoData)
          .value("UnphysicalClamped", Warning::UnphysicalClamped)
          .value("UnphysicalCoatingClamped", Warning::UnphysicalCoatingClamped)
          .value("UnphysicalEmbeddedCoatingClamped", Warning::UnphysicalEmbeddedCoatingClamped)
          .value("UnphysicalInterlayerClamped", Warning::UnphysicalInterlayerClamped)
          .value("InsensitiveCoatingSubstrateSide", Warning::InsensitiveCoatingSubstrateSide)
          .value("InsensitiveEmbeddedCoatingSubstrateSide",
                 Warning::InsensitiveEmbeddedCoatingSubstrateSide)
          .value("InsensitiveCoatingInterlayerSide", Warning::InsensitiveCoatingInterlayerSide)
          .value("InsensitiveInterlayer", Warning::InsensitiveInterlayer)
          .value("InsensitiveThicknessReduction", Warning::InsensitiveThicknessReduction);

        py::enum_<ReflectanceChoice>(mod, "ReflectanceChoice")
          .value("Front", ReflectanceChoice::Front)
          .value("Back", ReflectanceChoice::Back)
          .value("Average", ReflectanceChoice::Average);

        py::enum_<Medium>(mod, "Medium")
          .value("Air", Medium::Air)
          .value("Glass", Medium::Glass)
          .value("PVB", Medium::PVB);
    }

    void register_diagnostics(py::module & mod)
    {
        using CompoundProduct::Diagnostic;
        py::class_<Diagnostic>(mod, "Diagnostic")
          .def_readonly("wavelength", &Diagnostic::wavelength)
          .def_readonly("warning", &Diagnostic::warning);

        py::class_<Tolerances>(mod, "Tolerances")
          .def(py::init([](const double limitOfDetection,
                           const double sensitivityThreshold,
                           const double interlayerSensitivityThreshold,
                           const bool clampToPhysical) {
                   return Tolerances{.limitOfDetection = limitOfDetection,
                                     .sensitivityThreshold = sensitivityThreshold,
                                     .interlayerSensitivityThreshold =
                                       interlayerSensitivityThreshold,
                                     .clampToPhysical = clampToPhysical};
               }),
               py::arg("limit_of_detection") = Tolerances{}.limitOfDetection,
               py::arg("sensitivity_threshold") = Tolerances{}.sensitivityThreshold,
               py::arg("interlayer_sensitivity_threshold") =
                 Tolerances{}.interlayerSensitivityThreshold,
               py::arg("clamp_to_physical") = Tolerances{}.clampToPhysical)
          .def_readwrite("limit_of_detection", &Tolerances::limitOfDetection)
          .def_readwrite("sensitivity_threshold", &Tolerances::sensitivityThreshold)
          .def_readwrite("interlayer_sensitivity_threshold",
                         &Tolerances::interlayerSensitivityThreshold)
          .def_readwrite("clamp_to_physical", &Tolerances::clampToPhysical);
    }

    //! Texts, classes and summary of the warnings (WinCalc src/compound_product_warnings.h).
    void register_warning_messages(py::module & mod)
    {
        py::enum_<wincalc::Warning_Severity>(mod, "WarningSeverity")
          .value("Warning", wincalc::Warning_Severity::WARNING)
          .value("Severe", wincalc::Warning_Severity::SEVERE);

        mod.def("warning_message",
                &wincalc::warning_message,
                py::arg("warning"),
                "Text that describes a warning of the compound product functions.");
        mod.def("warning_severity", &wincalc::warning_severity, py::arg("warning"));

        using Count = wincalc::Warning_Count;
        py::class_<Count>(mod, "WarningCount")
          .def_readonly("warning", &Count::warning)
          .def_readonly("wavelengths", &Count::wavelengths);

        using Summary = wincalc::Warning_Summary;
        py::class_<Summary>(mod, "WarningSummary")
          .def_readonly("warnings", &Summary::warnings)
          .def_readonly("severe", &Summary::severe)
          .def_readonly("counts", &Summary::counts)
          .def_readonly("recommendation", &Summary::recommendation);

        mod.def("warning_summary",
                &wincalc::warning_summary,
                py::arg("diagnostics"),
                "Summary of the diagnostics of one calculation.");
    }

    template<typename Value>
    void register_with_diagnostics(py::module & mod, const std::string & name)
    {
        using Result = CompoundProduct::WithDiagnostics<Value>;
        py::class_<Result>(mod, name.c_str())
          .def_readonly("value", &Result::value)
          .def_readonly("diagnostics", &Result::diagnostics);
    }

    void register_components(py::module & mod)
    {
        py::class_<Bulk> bulkClass(mod, "Bulk");
        // The result type is registered before the function that returns it.
        register_with_diagnostics<Bulk>(mod, "BulkWithDiagnostics");
        bulkClass
          .def(py::init([](const CSeries & tau,
                           const double thickness,
                           const std::optional<Medium> & medium) {
                   return Bulk{.tau = tau, .thickness = thickness, .medium = medium};
               }),
               py::arg("tau"),
               py::arg("thickness"),
               py::arg("medium") = std::optional<Medium>())
          .def_readwrite("tau", &Bulk::tau)
          .def_readwrite("thickness", &Bulk::thickness)
          .def_readwrite("medium", &Bulk::medium)
          .def("at_thickness",
               &Bulk::atThickness,
               py::arg("new_thickness"),
               py::arg_v("tolerances", Tolerances{}, "Tolerances()"));

        py::class_<InterfaceSide>(mod, "InterfaceSide")
          .def(py::init([](const CSeries & t, const CSeries & r, const std::optional<Medium> & medium) {
                   return InterfaceSide{.t = t, .r = r, .medium = medium};
               }),
               py::arg("t"),
               py::arg("r"),
               py::arg("medium") = std::optional<Medium>())
          .def_readwrite("t", &InterfaceSide::t)
          .def_readwrite("r", &InterfaceSide::r)
          .def_readwrite("medium", &InterfaceSide::medium);

        py::class_<Monolithic>(mod, "Monolithic")
          .def(py::init([](const CSeries & surfaceReflectance, const Bulk & bulk) {
                   return Monolithic{.surfaceReflectance = surfaceReflectance, .bulk = bulk};
               }),
               py::arg("surface_reflectance"),
               py::arg("bulk"))
          .def_readwrite("surface_reflectance", &Monolithic::surfaceReflectance)
          .def_readwrite("bulk", &Monolithic::bulk);
    }

    //! `append` on a part that is not an Assembly yet. It exists in Python only and is the same
    //! as `Assembly(part).append(bulk, next_part)`.
    template<typename Part, typename PythonClass>
    void def_append(PythonClass & bound)
    {
        bound
          .def(
            "append",
            [](const Part & self, const Bulk & bulk, const Interface & part) {
                return Assembly(self).append(bulk, part);
            },
            py::arg("bulk"),
            py::arg("part"))
          .def(
            "append",
            [](const Part & self, const Bulk & bulk, const ExternalProperties & part) {
                return Assembly(self).append(bulk, part);
            },
            py::arg("bulk"),
            py::arg("part"))
          .def(
            "append",
            [](const Part & self, const Bulk & bulk, const Assembly & part) {
                return Assembly(self).append(bulk, part);
            },
            py::arg("bulk"),
            py::arg("part"))
          .def(
            "append",
            [](const Part & self, const Bulk & bulk) { return Assembly(self).append(bulk); },
            py::arg("bulk"),
            "Adds a bulk layer that is followed by an interface without reflection.");
    }

    template<typename PythonClass>
    void def_deconstructions(PythonClass & bound)
    {
        bound
          .def("deconstruct_monolithic",
               &ExternalProperties::deconstructMonolithic,
               py::arg("thickness"),
               py::arg_v("choice", ReflectanceChoice::Average, "ReflectanceChoice.Average"),
               py::arg_v("tolerances", Tolerances{}, "Tolerances()"))
          .def("deconstruct_coating",
               &ExternalProperties::deconstructCoating,
               py::arg("substrate"),
               py::arg("coated_side"),
               py::arg_v("tolerances", Tolerances{}, "Tolerances()"))
          .def("deconstruct_interlayer",
               &ExternalProperties::deconstructInterlayer,
               py::arg("front"),
               py::arg("back"),
               py::arg("thickness"),
               py::arg_v("tolerances", Tolerances{}, "Tolerances()"))
          .def("deconstruct_embedded_coating",
               &ExternalProperties::deconstructEmbeddedCoating,
               py::arg("front"),
               py::arg("back"),
               py::arg("interlayer"),
               py::arg_v("coated_pane", Side::Front, "Side.Front"),
               py::arg_v("tolerances", Tolerances{}, "Tolerances()"))
          .def("deconstruct_double_monolithic",
               py::overload_cast<const Monolithic &, const Monolithic &, const Tolerances &>(
                 &ExternalProperties::deconstructDoubleMonolithic, py::const_),
               py::arg("front"),
               py::arg("back"),
               py::arg_v("tolerances", Tolerances{}, "Tolerances()"))
          .def("deconstruct_double_monolithic",
               py::overload_cast<const Interface &,
                                 const Bulk &,
                                 const Interface &,
                                 const Bulk &,
                                 const Tolerances &>(
                 &ExternalProperties::deconstructDoubleMonolithic, py::const_),
               py::arg("front_surface"),
               py::arg("front_bulk"),
               py::arg("back_surface"),
               py::arg("back_bulk"),
               py::arg_v("tolerances", Tolerances{}, "Tolerances()"));
    }

    void register_parts(py::module & mod)
    {
        py::class_<Interface> interfaceClass(mod, "Interface");
        interfaceClass
          .def(py::init([](const InterfaceSide & front, const InterfaceSide & back) {
                   return Interface{.front = front, .back = back};
               }),
               py::arg("front"),
               py::arg("back"))
          .def_readwrite("front", &Interface::front)
          .def_readwrite("back", &Interface::back)
          .def("flipped", &Interface::flipped);

        register_with_diagnostics<Monolithic>(mod, "MonolithicWithDiagnostics");
        register_with_diagnostics<Interface>(mod, "InterfaceWithDiagnostics");

        py::class_<ExternalProperties> externalClass(mod, "ExternalProperties");
        externalClass
          .def(py::init([](const CSeries & Tf, const CSeries & Tb, const CSeries & Rf, const CSeries & Rb) {
                   return ExternalProperties{.Tf = Tf, .Tb = Tb, .Rf = Rf, .Rb = Rb};
               }),
               py::arg("Tf"),
               py::arg("Tb"),
               py::arg("Rf"),
               py::arg("Rb"))
          .def_readwrite("Tf", &ExternalProperties::Tf)
          .def_readwrite("Tb", &ExternalProperties::Tb)
          .def_readwrite("Rf", &ExternalProperties::Rf)
          .def_readwrite("Rb", &ExternalProperties::Rb)
          .def("flipped", &ExternalProperties::flipped);
        def_deconstructions(externalClass);

        py::class_<Assembly::Segment>(mod, "AssemblySegment")
          .def_readonly("bulk", &Assembly::Segment::bulk)
          .def_readonly("back_interface", &Assembly::Segment::backInterface);

        py::class_<Assembly>(mod, "Assembly")
          .def(py::init<const Interface &>(), py::arg("front_part"))
          .def(py::init<const ExternalProperties &>(), py::arg("front_part"))
          .def("append",
               py::overload_cast<const Bulk &, const Interface &>(&Assembly::append, py::const_),
               py::arg("bulk"),
               py::arg("part"))
          .def("append",
               py::overload_cast<const Bulk &, const ExternalProperties &>(&Assembly::append,
                                                                           py::const_),
               py::arg("bulk"),
               py::arg("part"))
          .def("append",
               py::overload_cast<const Bulk &, const Assembly &>(&Assembly::append, py::const_),
               py::arg("bulk"),
               py::arg("part"))
          .def("append",
               py::overload_cast<const Bulk &>(&Assembly::append, py::const_),
               py::arg("bulk"),
               "Adds a bulk layer that is followed by an interface without reflection.")
          .def("flipped", &Assembly::flipped)
          .def("front", &Assembly::front)
          .def("segments", &Assembly::segments)
          .def("external_properties", &Assembly::externalProperties);

        // Registered after Assembly, which is the return type of these functions.
        def_append<Interface>(interfaceClass);
        def_append<ExternalProperties>(externalClass);
    }

    void register_functions(py::module & mod)
    {
        mod.def("non_reflecting_interface",
                &CompoundProduct::nonReflectingInterface,
                py::arg("wavelengths"),
                py::arg("front_medium") = std::optional<Medium>(),
                py::arg("back_medium") = std::optional<Medium>());
        mod.def("uncoated_interface", &CompoundProduct::uncoatedInterface, py::arg("substrate"));
        mod.def("common_wavelengths", &CompoundProduct::commonWavelengths, py::arg("products"));

        mod.def("external_properties",
                &wincalc::external_properties,
                py::arg("product"),
                "Measured properties of a parsed product. Wavelengths are in microns.");
        mod.def("thickness_meters", &wincalc::thickness_meters, py::arg("product"));
        mod.def("deconstruct_monolithic",
                &wincalc::deconstruct_monolithic,
                py::arg("product"),
                py::arg_v("choice", ReflectanceChoice::Average, "ReflectanceChoice.Average"),
                py::arg_v("tolerances", Tolerances{}, "Tolerances()"),
                "Deconstructs a measured uncoated pane. Spectra and thickness are taken from "
                "the parsed product.");
        mod.def("at_common_wavelengths",
                &wincalc::at_common_wavelengths,
                py::arg("products"),
                "The same products, all given at one set of wavelengths.");
        mod.def("wavelength_data",
                &wincalc::wavelength_data,
                py::arg("properties"),
                "External properties as the wavelength data of ProductDataOpticalNBand.");
    }
}   // namespace

void register_compound_product_bindings(py::module & mod)
{
    register_series(mod);
    register_enumerations(mod);
    register_diagnostics(mod);
    register_warning_messages(mod);
    register_components(mod);
    register_parts(mod);
    register_functions(mod);
}
