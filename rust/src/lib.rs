use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;
use pyo3::types::PyList;

/// Parse NSV string into a list of lists of str
#[pyfunction]
fn loads<'py>(py: Python<'py>, s: &str) -> PyResult<Bound<'py, PyList>> {
    let data = nsv::decode(s);

    // Convert Vec<Vec<String>> to Python list of lists
    let result = PyList::empty(py);
    for row in data {
        let py_row = PyList::empty(py);
        for cell in row {
            py_row.append(cell)?;
        }
        result.append(py_row)?;
    }

    Ok(result)
}

/// Serialize data to NSV string
#[pyfunction]
fn dumps(data: &Bound<'_, PyAny>) -> PyResult<String> {
    let mut writer = nsv::Writer::new(Vec::new());
    for row in data.try_iter()? {
        let row: Vec<PyBackedStr> = row?.try_iter()?.map(|cell| cell?.extract()).collect::<PyResult<_>>()?;
        writer.write_row(&row)?;
    }
    Ok(String::from_utf8(writer.into_inner())?)
}

/// A Python module implemented in Rust.
#[pymodule]
fn _rust(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(loads, m)?)?;
    m.add_function(wrap_pyfunction!(dumps, m)?)?;
    Ok(())
}

