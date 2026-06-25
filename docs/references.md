# References

The following published sources informed the engineering concepts, threshold values, and methodology implemented in the CO₂ Storage Screening Dashboard. No text has been copied; only engineering concepts and published numeric ranges have been used.

---

## Primary Standards and Guidelines

**ISO 27914:2017** — *Carbon dioxide capture, transportation and geological storage — Geological storage.* International Organization for Standardization. Geneva.
> Provides the principal international standard for geological CO₂ storage operations. Informs site selection criteria, monitoring principles, and containment requirements.

**IPCC Special Report on Carbon Dioxide Capture and Storage (SRCCS), Chapter 5.** Metz, B., Davidson, O., de Coninck, H., Loos, M., and Meyer, L. (eds). Cambridge University Press, 2005.
> The foundational scientific reference for CO₂ storage feasibility, including depth requirements (>800 m), capacity estimation approaches, and risk framework. Freely available from the IPCC website.

**NETL Best Practices: Site Screening, Site Selection, and Site Characterization for Geologic Storage Projects.** National Energy Technology Laboratory, DOE/NETL-2017/1844.
> Practical engineering guidance on site screening criteria, including minimum depth, permeability, porosity, caprock requirements, and fault proximity considerations.

**NETL Best Practices: Risk Management and Simulation for Geologic Storage Projects.** National Energy Technology Laboratory.
> Informs hard-stop criteria and containment risk assessment approach.

---

## SPE and Industry Technical Reports

**SPE 139428** — Hovorka, S.D., et al. *Monitoring a Large-Volume Injection at Cranfield, Mississippi.* Society of Petroleum Engineers, 2011.
> Provides context for permeability thresholds and injectivity benchmarks for saline aquifer CO₂ storage.

**SPE 134891** — Gibson-Poole, C.M., et al. *Assessment of CO₂ Storage Capacity in Saline Aquifers.* SPE, 2010.
> Informs the scoring approach for areal extent and structural trap characterisation.

---

## IEAGHG Publications

**IEAGHG Report 2011/06** — *Existing Well Examination and Recommendations.* IEA Greenhouse Gas R&D Programme.
> Basis for legacy well density threshold and per-well integrity assessment requirements.

**IEAGHG Report 2010/04** — *Injection Well Performance.* IEA Greenhouse Gas R&D Programme.
> Informs injectivity index benchmarks and fracture pressure margin requirements.

---

## DNV GL / DNV Standards

**DNV GL RP-J203** — *Geological Storage of Carbon Dioxide.* DNV GL, 2012.
> Informs caprock thickness and quality assessment criteria.

---

## Regulatory Guidance

**European Commission CCS Directive (2009/31/EC)** — *Directive on the geological storage of carbon dioxide.* Official Journal of the European Union.
> Regulatory context for storage site characterisation requirements.

**US EPA Underground Injection Control Program** — *Class VI Well Program: Geologic Sequestration of Carbon Dioxide.* Environmental Protection Agency.
> Provides US regulatory context for minimum depth, area of review, and pressure monitoring requirements.

---

## CO₂ Physical Properties

**NIST WebBook** — National Institute of Standards and Technology. *Thermophysical Properties of Fluid Systems.*
> Source for CO₂ critical point (Tc = 31.1°C, Pc = 7.38 MPa) and supercritical density data used in temperature suitability scoring.

---

## Additional Reading

Bachu, S. (2008). *CO₂ storage in geological media: Role, means, status and barriers to deployment.* Progress in Energy and Combustion Science, 34(2), 254–273.

Chadwick, R.A. et al. (2008). *Best Practice for the Storage of CO₂ in Saline Aquifers.* British Geological Survey Occasional Publication No. 14.

Holloway, S. (2001). *Storage of fossil fuel-derived carbon dioxide beneath the surface of the earth.* Annual Review of Energy and the Environment, 26, 145–166.

---

## Recommended Methodological References (gap analysis)

The following references *should* support specific parts of the implementation
but are not yet incorporated. They are listed honestly as recommended-to-add,
not as claims that they state any particular threshold. See
[scientific_review.md](scientific_review.md) §5 for the per-item rationale.

- **Fracture-gradient / in-situ stress** (injectivity pressure margin):
  Zoback, M.D. (2007). *Reservoir Geomechanics.* Cambridge University Press.
- **Permeability log-normality** (basis for the lognormal Monte Carlo option):
  Jensen, J.L. et al. (2000). *Statistics for Petroleum Engineers and Geoscientists.* Elsevier.
- **Uncertainty propagation & sensitivity analysis** (the `uncertainty` module;
  note OAT is *local* and ignores interactions):
  Saltelli, A. et al. (2008). *Global Sensitivity Analysis: The Primer.* Wiley.

The categorical reservoir-type and structural-setting scores are expert
engineering judgement with no single citable source, and are labelled as such
rather than given a spurious reference.

---

*This list is not exhaustive. Users conducting site-specific assessments should consult current local regulatory guidance and recent peer-reviewed literature appropriate to their basin and jurisdiction.*
