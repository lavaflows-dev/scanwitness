*** Settings ***
Library    scanwitness.robot.ScanWitnessLibrary

*** Variables ***
${REFERENCE}    ${CURDIR}/../data/reference.xyz
${TEST}         ${CURDIR}/../data/test.xyz
${EVIDENCE}     ${OUTPUT DIR}/scanwitness

*** Test Cases ***
Point Cloud Meets The Default Policy
    ${result}=    Point Clouds Should Match
    ...    ${REFERENCE}
    ...    ${TEST}
    ...    ${EVIDENCE}
    Last Comparison Status Should Be    PASS
    Last KPI Should Pass    hausdorff
    Log    Report: ${result}[report_path]
