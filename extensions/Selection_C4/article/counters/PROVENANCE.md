# Source data and processing

## USTC-TFC2016

The ustc/ directory contains 31,955 derived UDP/IPv4 flow rows from nine source groups in USTC-TFC2016. The source repository credits Wei Wang and David Lu and acknowledges echowei/DeepTraffic.

- Source repository https://github.com/davidyslu/USTC-TFC2016
- Geodo source example https://github.com/davidyslu/USTC-TFC2016/blob/master/Malware/Geodo.7z
- Upstream license https://github.com/davidyslu/USTC-TFC2016/blob/master/LICENSE

The derived USTC tables in ustc/ are supplied under the Mozilla Public License, version 2.0. The license text is included in ustc/MPL-2.0.txt and is available at https://mozilla.org/MPL/2.0/. This notice applies to the USTC-derived inputs. It does not assign a license to other materials.

The transformation groups IPv4 UDP traffic by unordered endpoint pair, retains the first observed direction and reports packet counts, UDP payload byte totals, elapsed seconds and a bidirectionality indicator. The retained groups are Cridex, FTP, Geodo, MySQL, Htbot, Miuref, Tinba, Zeus and Neris. File names preserve the source categories. Source membership supplies the benchmark label.

## Local training observations

The local/ directory contains 371 derived observations from four collection sessions on a researcher's personal laptop running Ubuntu. Five application groups supplied training data only. These rows contain the same six numerical measurements as the USTC tables. The application names are retained in the filenames. The tables omit addresses, ports, payload content, absolute timestamps, host paths and account identifiers. Duration and traffic volume remain observable. The upstream USTC license does not govern the local collection.

## Scope

The ordered numerical tables are the starting point for the included refit. The historical packet captures are not part of the deposit. See source/REBUILD.md for the reconstruction method and validation scope. The CESNET-QUIC22 data source and the independent scoring procedure are described in README.md.
