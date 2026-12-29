# Coding conventions and standards

For the moment, this page is a placeholder, but I will use it to make 
a note of things which occur to me and need to be mentioned when this
document is upgraded to a more complete/considered version.

Releases of this project will conform to 
[Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html)
but there is no expectation that there will ever be a release of 
the project with a non-zero major version number.  

Under Semantic Versioning Specification rule 4, until a baseline 
with version number >= 1.0.0 is published, the project makes no 
commitments to any kind of forward or backward interoperability 
between published baselines.

## Deployment targets

The primary deployment target for this project is a single-purpose appliance
dedicated to running only the maneline app and its dependencies, hosted on 
a low power small-form-factor computer comparable to Raspberry Pi, Intel NUC etc.

The project can also be run on a desktop computer running a Linux distribution
from the Debian/Ubuntu family, or (with changes probably required to some build-time
or run-time scripting) other Linux distributions.  
This is the development platform for the project.

Some versions may also run OK on some versions of macOS, but some features
under development are not expected to work on macOS and may cause breakage at 
build-time and/or run-time on that platform.  Testing on macOS is presently manual,
sporadic and can only be executed on very old hardware (MBP-mid2012 running macOS
10.15 Catalina, MBP-late2011 running OCLP's version of macOS 15.7).  Given the 
age of the available hardware I have no confidence that testing on these devices
provides useful guarantees to owners of less ancient hardware, so testing 
on macOS will not be attempted for future patch release baselines in the 0.3.X series,
but I will consider doing some macOS testing and minor rework to resolve issues found
if/when I am preparing for a 0.4.0 release.

<span style="color:red; font-size:large; font-weight:bold">

This project is experimental, depends on many third-party software components,
some of which may be described as: bleeding-edge; not-well-secured; 
no-longer-maintained; or generally inappropriate-to-deploy-on-a-device-used-for-work.

The single-purpose primary target restriction is intended to emphasize that 
in order to get maneline running, the host machine OS install will need to be 
reconfigured using admin credentials in ways which may affect the operation 
and security of processes associated with any other purposes the host is used for.

Just because maneline can run on a laptop/desktop host with a specific version of 
Linux or macOS, does not mean it should - it is the responsibility of the user to 
decide it is appropriate to use the host in that way, given a risk model for 
other things the user or other people do on that host.

In the opinion of the primary developer of this software, 
<u>maneline should not be run</u>
on any machine used for work including a corporate desktop or laptop or any machine
which holds local credentials for login, API or VPN access to any corporate resource 
of any employer/customer.

</span>

## Component architecture

The following subdirectories under the root of a git sandbox of the 
maneline project are considered to be top level components of the 
maneline framework.

* maneline-lib

  A multi-package Java library which can be integrated into a 
  maneline app for a specific OS/platform.

* desktop-app

  A Java application which depends on maneline-lib and implements a 
  console command line application for Linux which connects to various
  supported Fender Mustang modelling guitar amplifier models and allows
  the user to download preset definitions and send commands to switch 
  the active preset on an amp.  

  A future version of this application may support upload of manually 
  imported/edited preset definitions to the amplifier, but there is no intention
  to extend this to provide a GUI for viewing or editing preset definitions
  or the parameters of the currently selected preset within the application.

  Some versions of application may, be equally able to run on some versions
  of macOS, but macOS testing is presently sporadic and successful 
  execution of the application on macOS is not presently a precondition
  for integration into the main branch of the Git repository or for 
  creation of a release baseline.

* web-app

  A web server application, presently implemented in Lua, which runs the 
  desktop-app CLI program as a subprocess and presents a web UI which
  shows the state of the connected amp, and provides a control UI which 
  allows the user to switch presets, and also to view log and configuration
  data exchanged between the CLI app and the connected amp(s) during the 
  current and prior sessions.

  It is possible that the web app might be re-implemented at some time in the 
  future in a different language (Python and nodeJS/Javascript being the 
  most likely languages).  If this happens it is likely that the new language
  app will be developed side-by-side with the Lua app in a separate directory 
  under web-app, and the Lua and new language version may share resources
  under web-app/web_ui.

  It is also possible and intended that alternate web-app implementations may 
  come to exist, either alongside the existing one in the maneline git 
  repository or (at some future time, depending on release artifacts published
  from maneline's github repo) in repositories owned by other developers.

* console-display-app

  This component consists of a set of Python scripts which implement 
  a read-only graphical view of the state of the amp and the current 
  selected preset.  This view also contains text and 2D-barcode 
  representations of the URL required for a browser to connect to the
  control UI provided by the web-app.  On a RPi or similar host 

* android-app

  An Android application coded in Java which depends on maneline-lib and
  implements a mobile user interface which allows the user to send commands
  to switch presets.

  This application is presently excluded from the framework build, and is 
  not guaranteed to compile, however it may be fixed and reinstated to the 
  build at some time in the future.

* usb-hid

  The source code of an MIT-licensed third party Java library required by 
  android-app,  with modifications required to allow it to be built under 
  current Java/Android SDK versions.

  I have raised issue #9 to cover considering these changes back to the 
  upstream project, however that project appears to have been dormant 
  since late 2017, and is probably unlikely to release an updated 
  version via MavenCentral or any other public archive accessible 
  under the gradle build framework in use, so the local copy may be 
  the least worst way of satisfying this dependency if the android-app
  component returns to the build.

## Languages

Languages listed in the bullet list directly below should be considered 
intentional selections for the domains described.

From time to time the project may add components in other languages as
for experimental or convenience purposes.  

* Java 

  The maneline CLI app is implemented in Java, and presently expects to be
  built on the primary (Linux Debian/Ubuntu) development environment using 
  the openjdk-25-jdk Debian package for the distribution in use.

  The choice of Java for this component allows the maneline-lib was originally
  made so that this single library could contain code to be shared between the 
  desktop-app and android-app components.  Although the android-app component 
  is presently excluded from the build, the separation between maneline-lib
  and desktop-app is considered to be good for testability and is unlikely to 
  change.

* Lua

  The web app is implemented in Lua (recently upgraded from Lua 5.1 to Lua 5.4
  using the .deb packages available in the OS repository).

  Lua was originally selected for in this role as it was seen as a low-CPU-demand
  language option.  Current development experience suggests that even on a device
  as underpowered as the RPi02w, CPU consumption by the web-app logic is not a 
  major constraint for a good UX, hence the possibility mentioned above that 
  web-app may be reimplemented in another language at some time in the future.

* Python

  Component console-display-app is presently implemented in Python.  There are also
  a number of build-time, release-time and run-time scripts in Python which form 
  part of the project.

* Bourne shell/Bourne Again Shell

  Some build-time, release-time and run-time scripts in Python which form 
  part of the project are implemented using these shells.

  Shell scripts in the project should start with a conventional hashbang line,
  and this should reference the generic Bourne shell /bin/sh unless there 
  is a documented dependency on a feature of /bin/bash which is not available
  in /bin/sh.

## Principles

The '[Zen of Python](https://peps.python.org/pep-0020/)' rules are recommended 
for source code of this project in all languages.

In particular Readability is more important than Efficiency, Compactness, and 
practically everything else except Correctness.


