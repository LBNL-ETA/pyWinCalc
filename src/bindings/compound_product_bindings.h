#pragma once

#include <pybind11/pybind11.h>

namespace py = pybind11;

void register_compound_product_bindings(py::module &mod);
