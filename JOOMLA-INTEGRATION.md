# Linking from Joomla

Create an external URL menu item pointing to the public playground or host the extracted static files in your own public asset directory. Link to its index.html. The playground works without server-side PHP or database credentials. Verify that the asset directory serves JavaScript, CSS and UTF-8 correctly.

A public site should link to a publicly hosted playground. Loopback notebook URLs refer to the visitor's device. Personal notebooks, the workstation database and Joomla administration do not take part in Pages hosting.

This release includes a standalone static integration path. A Joomla extension, authenticated bridge and private workstation deployment were outside the Community build's validation.


## Scientific Strategy Laboratory

Create a Joomla menu item of type System Links → URL, title **Scientific Strategy Laboratory**, pointing at the deployed `playground/science.html`. For a workstation-only installation copy the full offline HTML distribution into a new static media subdirectory under the existing portal and link to its science.html. Keep JavaScript, PNG and CSS files together. Test a local S01 run and JSON export with a normal portal account. The private registry patch uses a separate scientific notebook in the runtime data directory.
