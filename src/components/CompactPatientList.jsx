export default function CompactPatientList({ values, empty = 'Non renseignées' }) {
  if (!values?.length) return empty
  if (values.length === 1 && values[0].length <= 80) return values[0]
  return <details className="compact-patient-list"><summary>{values.length} élément{values.length > 1 ? 's' : ''} déclaré{values.length > 1 ? 's' : ''}</summary><ul>{values.map((value, index) => <li key={`${value}-${index}`}>{value}</li>)}</ul></details>
}
