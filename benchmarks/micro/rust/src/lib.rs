use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyList, PyString};

/// Same as in the shipped extension
#[pyfunction]
fn loads<'py>(py: Python<'py>, s: &str) -> PyResult<Bound<'py, PyList>> {
    let data = nsv::decode(s);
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

/// Same as in the shipped extension
#[pyfunction]
fn dumps(data: Vec<Vec<String>>) -> PyResult<String> {
    Ok(nsv::encode(&data))
}

/// loads without allocating a String for every cell
#[pyfunction]
fn loads_borrowing<'py>(py: Python<'py>, s: &str) -> PyResult<Bound<'py, PyList>> {
    let result = PyList::empty(py);
    for row in nsv::decode_bytes(s.as_bytes()) {
        let py_row = PyList::empty(py);
        for cell in row {
            let cell = std::str::from_utf8(&cell).expect("cells of valid UTF-8 are valid UTF-8");
            py_row.append(PyString::new(py, cell))?;
        }
        result.append(py_row)?;
    }
    Ok(result)
}

#[pyfunction]
fn loads_bytes<'py>(py: Python<'py>, b: &[u8]) -> PyResult<Bound<'py, PyList>> {
    let result = PyList::empty(py);
    for row in nsv::decode_bytes(b) {
        let py_row = PyList::empty(py);
        for cell in row {
            py_row.append(PyBytes::new(py, &cell))?;
        }
        result.append(py_row)?;
    }
    Ok(result)
}

#[pyfunction]
fn dumps_bytes<'py>(py: Python<'py>, data: Vec<Vec<Vec<u8>>>) -> Bound<'py, PyBytes> {
    PyBytes::new(py, &nsv::encode_bytes(&data))
}

/// The part of loads before any Python objects are created
#[pyfunction]
fn decode_only(s: &str) -> usize {
    std::hint::black_box(nsv::decode(s)).len()
}

/// The part of dumps before any encoding
#[pyfunction]
fn extract_only(data: Vec<Vec<String>>) -> usize {
    std::hint::black_box(data).len()
}

#[pymodule]
fn _candidates(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(loads, m)?)?;
    m.add_function(wrap_pyfunction!(dumps, m)?)?;
    m.add_function(wrap_pyfunction!(loads_borrowing, m)?)?;
    m.add_function(wrap_pyfunction!(loads_bytes, m)?)?;
    m.add_function(wrap_pyfunction!(dumps_bytes, m)?)?;
    m.add_function(wrap_pyfunction!(decode_only, m)?)?;
    m.add_function(wrap_pyfunction!(extract_only, m)?)?;
    Ok(())
}
