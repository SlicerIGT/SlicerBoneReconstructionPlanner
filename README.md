<!--
![3DSlicerLogo-HorizontalF](https://user-images.githubusercontent.com/19158307/224816407-62cc7791-743c-4c4c-a1fe-32f753553ab1.svg)
![](BoneReconstructionPlanner.jpg)
-->
<table style="border:hidden">
<tr>
<td><img src="https://raw.githubusercontent.com/Slicer/Slicer/master/Applications/SlicerApp/Resources/Images/Slicer-Logo.png" height="300"/></td>
<td><img src="BoneReconstructionPlanner.jpg" height="300"/></td>
</tr>
</table>

# BoneReconstructionPlanner

![Slicer 5.13.0-2026-11-22](https://img.shields.io/badge/Slicer-5.13.0--2026--11--22-blue)
[![License](https://img.shields.io/badge/License-BSD_3--Clause-blue.svg)](https://opensource.org/licenses/BSD-3-Clause) 
[![DOI: 10.1016/j.stlm.2023.100109](https://img.shields.io/badge/DOI-10.1016/j.stlm.2023.100109-blue.svg)](https://www.sciencedirect.com/science/article/pii/S2666964123000103)
[![Citations on Semantic Scholar](https://img.shields.io/badge/dynamic/json?label=Citations&query=%24.citationCount&url=https%3A%2F%2Fapi.semanticscholar.org%2Fgraph%2Fv1%2Fpaper%2FDOI%3A10.1016%2Fj.stlm.2023.100109%3Ffields%3DcitationCount)](https://www.sciencedirect.com/science/article/pii/S2666964123000103#section-cited-by)
[![Video tutorial](https://img.shields.io/badge/YouTube-Tutorial-red?logo=youtube)](https://www.youtube.com/playlist?list=PLK3OXBXiUtxE)
[![GitHub forks](https://img.shields.io/github/forks/SlicerIGT/SlicerBoneReconstructionPlanner?style=social)](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/fork)
[![GitHub stars](https://img.shields.io/github/stars/SlicerIGT/SlicerBoneReconstructionPlanner?style=social)](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/stargazers)
![GitHub Downloads (all assets, all releases)](https://img.shields.io/github/downloads/SlicerIGT/SlicerBoneReconstructionPlanner/total)
[![Last commit](https://img.shields.io/github/last-commit/SlicerIGT/SlicerBoneReconstructionPlanner)](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/commits/main)
[![Commit activity](https://img.shields.io/github/commit-activity/y/SlicerIGT/SlicerBoneReconstructionPlanner)](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/graphs/commit-activity)
[![Slicer Forum](https://img.shields.io/badge/Slicer_Forum-BRP_thread-blue?logo=discourse)](https://discourse.slicer.org/t/bone-reconstruction-planner/19289)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy_Me_a_Coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/mauigna06)
[![GitHub Sponsors](https://img.shields.io/badge/GitHub_Sponsors-mauigna06-EA4AAA?logo=githubsponsors)](https://github.com/sponsors/mauigna06)

A [3D Slicer](https://www.slicer.org/) extension for virtual surgical planning of mandibular reconstruction with vascularized fibula free flap and generation of patient-specific surgical guides. 


<table>
<tr>
<td align ="center">Virtual Surgery Planning</td>
<td align ="center">Patient-specific Surgical Guides</td>
</tr>
<tr>
<td><img src="BoneReconstructionPlanner/Resources/Pictures/screenshotPlanning.png" width="500"/></td>
<td><img src="BoneReconstructionPlanner/Resources/Pictures/screenshotPatientSpecificSurgicalGuides.png" width="500"/></td>
</tr>
<tr>
<td align ="center">Custom Fibula Guide Use</br><img src="BoneReconstructionPlanner/Resources/Pictures/photo3DPrintedFibulaGuideUse_gray.png" width="500"/><a href="BoneReconstructionPlanner/Resources/Pictures/photo3DPrintedFibulaGuideUse.png"></br>SEE ORIGINAL PHOTO</a></td>
<td align ="center">Neo Mandible</br><img src="BoneReconstructionPlanner/Resources/Pictures/photoNeoMandible_gray.png" width="500"/><a href="BoneReconstructionPlanner/Resources/Pictures/photoNeoMandible.png"></br>SEE ORIGINAL PHOTO</a></td>
</tr>
<tr>
<td align ="center" colspan="2">Pre Surgery Photo (left) and Post Surgery Photo (right) [*]</br><img src="BoneReconstructionPlanner/Resources/Pictures/photoPreAndPostSurgery.jpg" width="800"/></td>
</tr>
<tr>
<td align ="center">Pre Surgery Orthopantomogram [*]</br><img src="BoneReconstructionPlanner/Resources/Pictures/preSurgeryOrthopantomogram.jpg" width="500"/></td>
<td align ="center">Post Surgery Orthopantomogram [*]</br><img src="BoneReconstructionPlanner/Resources/Pictures/postSurgeryOrthopantomogram.jpg" width="600"/></td>
</tr>
<td align ="right" colspan="2">[*]: marked pictures belong to the same surgery and patient</td>
</tr>
</table>

# Developer statement

As an open-source developer committed to quality, I am dedicated to ensuring that our "medical" software meets the highest standards, with the goal of achieving ISO 13485 compliance in the future. If you encounter any bugs or issues, please [report them](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/issues/new), and I will work diligently to address and resolve them promptly. (This software is not FDA approved)

# Citations

If you use BoneReconstructionPlanner please cite our paper:
https://www.sciencedirect.com/science/article/pii/S2666964123000103

```bash
@article{MAISI2023100109,
   title = {In-house virtual surgical planning for mandibular reconstruction with fibula free flap: Case series and literature review},
   author = {Steve Maisi and Mauro Dominguez and Peta Charmaine Gilong and Chung Tze Kiong and Syarfa Hajam and Ahmad Fadhli Ahmad Badruddin and Han Fong Siew and Saravanan Gopalan and Kok Tuck Choon},
   journal = {Annals of 3D Printed Medicine},
   volume = {10},
   pages = {100109},
   year = {2023},
   issn = {2666-9641},
   doi = {https://doi.org/10.1016/j.stlm.2023.100109},
   url = {https://www.sciencedirect.com/science/article/pii/S2666964123000103},
   keywords = {Virtual surgical planning, In-house VSP, Fibula free flap, Mandibular reconstruction},
}
```

# Table of Contents
- [Overview](#bonereconstructionplanner)
- [Developer statement](#developer-statement)
- [Citations](#citations)
- [Introduction to BoneReconstructionPlanner](#introduction-to-bonereconstructionplanner)
  - [Benefits of using personalized surgical guides](#benefits-of-using-personalized-surgical-guides)
  - [Cons of using personalized surgical guides](#cons-of-using-personalized-surgical-guides)
  - [User Considerations](#user-considerations)
- [Interactive VSP Demo](#interactive-vsp-demo)
- [Teaser and Tutorial Videos](#teaser-and-tutorial-videos)
- [Documentation](#documentation)
  - [Whitepaper](#whitepaper)
- [Reported Use Cases](#reported-use-cases)
- [Sample Data](#sample-data)
- [Instructions](#instructions)
  - [Installing BoneReconstructionPlanner](#installing-bonereconstructionplanner)
  - [Saving the scene](#saving-the-scene)
  - [Segmentation (Preparation for Virtual Surgical Planning)](#segmentation-preparation-for-virtual-surgical-planning)
  - [AI Segmentation (Experimental)](#ai-segmentation-experimental)
  - [Virtual Surgical Planning](#virtual-surgical-planning)
  - [Personalized Fibula Guide Generation](#personalized-fibula-guide-generation)
  - [Create the Fibula Guide Base](#create-the-fibula-guide-base)
  - [Finish the Fibula Surgical Guide](#finish-the-fibula-surgical-guide)
  - [Personalized Mandible Surgical Guide](#personalized-mandible-surgical-guide)
  - [Mandible Reconstruction Simulation](#mandible-reconstruction-simulation)
  - [Export the planning outputs](#export-the-planning-outputs)
  - [Visualization options](#visualization-options)
- [User contact and feedback](#user-contact-and-feedback)
  - [Contact](#contact)
- [License](#license)

# Introduction to BoneReconstructionPlanner

From the engineering point of view this project attemps to be a What You See Is What You Get (WYSIWYG) editor. 

Historically, this project started as Mauro I. Dominguez (EIE, FCEIA, UNR) MScEng Final Project with PhD Andras Lasso (PerkLab, Queens) supervision and Dr Manjula Herath (Malmö University) clinical advice on 2021. After first semester of '21 the project is maintained and keeps growing from Mauro's ad-honorem work.

Its math is robust so you should be able to correctly modify the reconstruction digitally at submillimeter scales (i.e. at features-sizes your eyes will not be able to distinguish). 

Digital means ideal but real-world objects are not, and neither are our inputs (e.g. CT slice thickness, bone models triangle density, smoothing factor, fibula centerline, etc). In addition to that have in mind that other sources of errors (printer resolution, printing orientation, anatomic fit considerations, etc) will add up although most of the time they'll be negligible, that is assumed because complaints have not been [reported](#reported-use-cases).

As far as we know our BoneReconstructionPlanner custom surgical guides will be accurate and effective enough to be adequate tools. Although, you are invited to do a mock surgery to sawbones using BoneReconstructionPlanner designed instruments yourself and weight the results before attempting their use on a IRB-approved case.


## Benefits of using personalized surgical guides
- less total surgical time
- less ischemic time
- less length of hospital stay after surgery
- better osteotomies accuracy
- better neomandible contour, more aesthetic

## Cons of using personalized surgical guides
- VSP software license (free if using BoneReconstructionPlanner,
15k USD annual license if using commercial software)
- 3D printer, biocompatible material, sterilization (can be done
on an in-house 3D printing lab or outsourced)
- needs research-review-board or FDA approval
- half an hour preoperative plan (plenty net time is still saved)
- learning curve for new user or need of biomedical engineer or
qualified technician

## User Considerations
- There are some parameters like the distance between faces of the closing-wedge osteotomies of fibula that can be increased if desired.
- Deviations from the Virtual Surgical Plan could come from big slice thickness CTs, suboptimal segmentation to 3D model convertions, big extrusion layers while 3D printing the guides, not accounting for tool fitting (e.g. periosteum remainings over bone, boneSurface2guideSurface fitting, etc) and other reasons.

# Interactive VSP demo

<table>
<td align ="center">3D models of a finished Virtual Surgical Plan of a Mandibular Reconstruction using Fibula Pieces</br><img src="BoneReconstructionPlanner/Resources/Pictures/screenshot3DDemo.png" width="1000"/></br><a href="https://3dviewer.net/index.html#model=https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/blob/main/BoneReconstructionPlanner.gltf">Open on interactive viewer</a></td>
</tr>
</table>

# Teaser and Tutorial Videos

<table>
<tr>
<td align ="center" width="50%">Teaser</td>
<td align ="center" width="50%">NEW Tutorial</td>
</tr>
<tr>
<td align ="center" width="50%"><img src="https://img.youtube.com/vi/VcRCMlewAes/0.jpg" width="500"/></td>
<td align ="center" width="50%"><img src="https://img.youtube.com/vi/YttOe_4no7k/0.jpg" width="500"/></td>
</tr>
<tr>
<td align ="center" width="50%"><a href="https://www.youtube.com/watch?v=VcRCMlewAes">Watch on YouTube</a></td>
<td align ="center" width="50%"><a href="https://www.youtube.com/watch?v=FAH2Tbp9GTc&list=PLK3OXBXiUtxE&pp=0gcJCVMDOCosWNinsAgC">Watch on YouTube</a></td>
</tr>
</table>

# Documentation
## Coding & Reimbursement Notes
[Read more...](/Docs/CPT-codes-related.md)

## Whitepaper
- [Google slides](https://docs.google.com/presentation/d/1fMJOwBm4-TStrGy0NT975880UG0wlHEA3KAITjMazuw/) 
- [PDF](https://raw.githubusercontent.com/SlicerIGT/SlicerBoneReconstructionPlanner/main/Docs/BoneReconstructionPlanner-whitepaper.pdf)

# Reported Use Cases
See more than 40 plans of other users:
- [Around 25 informally documented uses (Stonia)](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/discussions/40)
- [One of the use cases by Dr. Manjula Herath (Sri Lanka)](https://discourse.slicer.org/t/bone-reconstruction-planner/19289)
- [One of the use cases by Dr. Steve Maisi (Malaysia)](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/discussions/58). Link to the [corresponding paper](https://www.sciencedirect.com/science/article/pii/S2666964123000103).

# Sample Data

- Example of minimum data needed for making [segmentations](#segmentation-preparation-for-virtual-surgical-planning) of bones (i.e. mandible CT and fibula CT with 1mm or less axial slice thinkness):
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/CTFibula.nrrd" >Fibula Scalar Volume</a>
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/CTMandible.nrrd" >Mandible Scalar Volume</a>

- Example of minimum data needed for a [VSP](#virtual-surgical-planning) (mandible CT, fibula CT, mandible segmentation and fibula segmentation):
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/FibulaSegmentation.seg.nrrd" >Fibula Segmentation</a>
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/MandibleSegmentation.seg.nrrd" >Mandible Segmentation</a>

- Finished VSP and guides design (using data similar to the provided above) that can already be loaded to Slicer and modified further:
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/TestPlanBRP_5.12.4.mrb" >Example Virtual Surgical Plan with Patient-Specific Surgical Guides</a>

- Example **.stl** models created by BoneReconstructionPlanner
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/example_FibulaSurgicalGuidePrototype.stl" >Anatomic Surgical Guide for Fibula</a>
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/example_MandibleSurgicalGuidePrototype.stl" >Anatomic Surgical Guide for Mandible</a>
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/example_MandibleReconstructionModel.stl" >Planned NeoMandible</a> for pre-operative titanium plate bending

- Toy VSP using a rib because a user wondered if it could be possible:
  - <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/TheoreticalPlanBRP_rib.mrb" >Theoretical Virtual Surgical Plan with a rib (Toy-example)</a>

- <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/releases/download/TestingData/Unofficial_BRP_Videotutorial_5.6.2_Spanish.zip" >Unofficial Spanish videotutorial</a> (credits to @marf-slicer)

# Instructions
(last validated September 30th, 2026)

## Installing BoneReconstructionPlanner

1. You need Slicer 5.13.0-2026-11-22 Preview. You have 2 options to download it:
   - Use a download link provided by Kitware: [Windows](https://slicer-packages.kitware.com/api/v1/item/6b0402f97bb34966825fcbc7/download), [Mac (Intel)](https://slicer-packages.kitware.com/api/v1/item/6b03dd357bb3496682561c34/download), [Mac (Apple Silicon)](https://slicer-packages.kitware.com/api/v1/item/6b03d4a87bb3496682537063/download), [Linux](https://slicer-packages.kitware.com/api/v1/item/6b03d46c7bb349668253583e/download)
2. Install Slicer (if you need help, follow [this document section](https://slicer.readthedocs.io/en/latest/user_guide/getting_started.html#installing-3d-slicer)).
3. Open Slicer.
4. Press Ctrl+4 to open the [Extensions Manager](https://slicer.readthedocs.io/en/latest/user_guide/extensions_manager.html#extensions-manager). Or click the upper-right icon with the letter 'E'.
5. Go to 'Install Extensions' tab.
6. On the upper-right search box write "BoneReconstructionPlanner".
7. Click install and give okay to install other extensions if asked (wait till ALL dependencies are installed completely). Then click "Restart" on the bottom-right corner.

To have in mind: every once in a while, you can enter the Extensions Manager and [check for updates](https://slicer.readthedocs.io/en/latest/user_guide/extensions_manager.html#update-extensions-for-slicer-stable-releases) of this extension to get latest bug fixes and added features.


## Saving the scene
- Save the surgical plan when you make relevant progress such as finishing the virtual surgical planning or creating the fibula or mandible guide. On the "Save and Export" section, click "Save plan..." and choose a file name. The whole scene (CTs, segmentations, plan and surgical guides) is saved as a single ".mrb" file. The next version of the last saved or loaded plan is suggested (e.g. "example_plan_v02.mrb" after "example_plan_v01.mrb"), so you keep your progress in different files.
- To continue a saved plan, click "Load plan..." on the same section and choose its ".mrb" file. The current scene is closed before loading the plan, so if it has data you are asked whether to save it first.
- Alternatively, you can [save](https://slicer.readthedocs.io/en/latest/user_guide/data_loading_and_saving.html#save-data) the scene by yourself. We suggest using the "Save scene as single file (.mrb file format)".


## Segmentation (Preparation for Virtual Surgical Planning)

Make a mandible segmentation and a fibula segmentation.

Example of a fibula segmentation:

0. CTs should have a recommended slice thickness of 0.65mm (or a maximum slice thickness of 1mm). [Load the study to Slicer](https://slicer.readthedocs.io/en/latest/user_guide/modules/dicom.html#basic-usage).
1. Go to the [segment editor](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmenteditor.html#segment-editor). Create a new segmentation. Create a new segment, name it 'fibula'.
2. Use threshold effect to select only bone. The lower threshold value should not be too high to lose detail (and the higher threshold value should be maximum). Check if your selected threshold value is okay if you can avoid [salt-and-pepper noise](https://en.wikipedia.org/wiki/Salt-and-pepper_noise) being added to the segmentation result. Suggested value: 200.
3. Use [scissors effect](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmenteditor.html#scissors) to keep only the fibula bone.
4. Use [Islands effect](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmenteditor.html#islands), select 'keep selected island' and click over the fibula to keep it. Click "Show 3D".
5. If successful, continue. If not, check out the [segmentation tutorials](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmenteditor.html#tutorials) and start over.
6. Go to Wrap Solidify effect, on Advanced button set the suggested configuration below (by @SteveMaisi) and click apply. (This is needed because it is recommended that bone segmentations have no holes inside so the assisted miterBox positioning algorithms work well).
![192679644-995cbed7-9732-4f87-a936-55e000179fc4](https://user-images.githubusercontent.com/19158307/193409717-40605b9b-e48f-4a51-8332-967a08a9e30c.png)
7. Correct new inaccurate protrusions if needed.
8. The bone segment (fibula in this case) can be anywhere in the segment list of the segmentation, you will select it in the segment selector of BoneReconstructionPlanner.

You'll have to do the same for the mandible in another segmentation node.

## AI Segmentation (Experimental)

> [!WARNING]
> AI segmentation is an experimental feature: it is still under development and its results have not been validated. The AI models were not trained specifically for mandible reconstruction planning, so their segmentations can miss thin bone, leave holes or include neighbouring bones. Always check the result slice by slice and correct it with the [Segment Editor](https://slicer.readthedocs.io/en/latest/user_guide/modules/segmenteditor.html#segment-editor) before you start the plan. If you are not sure about the result, do the [manual segmentation](#segmentation-preparation-for-virtual-surgical-planning) instead.

Instead of segmenting the bones by hand, BoneReconstructionPlanner can segment them with AI models from other Slicer extensions (they are installed together with BoneReconstructionPlanner):
- Head CT: [DentalSegmentator](https://github.com/gaudot/SlicerDentalSegmentator), an nnU-Net model run through the [NNUNet](https://github.com/KitwareMedical/SlicerNNUnet) extension. It creates a "Mandible" segment (the lower teeth and the mandibular canal are added to it) and an "Upper Skull" segment (the upper teeth are added to it).
- Leg/s CT: [FennecSeg](https://github.com/pycadd/SlicerFennecSeg) (limbs28 model, the default) or [MOOSE](https://github.com/mprires/SlicerMOOSE) (clin_ct_peripheral_bones model). Both create a "Left Fibula" and a "Right Fibula" segment. The other bones the model finds are kept, hidden, in the same segmentation.

After the AI model, a post-processing script refines the bone segments (it closes small gaps, fills holes and adjusts the borders to the cortical bone) so they are ready for the virtual surgical plan.

1. Click the search icon on the left of the module selector and write 'BoneReconstructionPlanner'. Click "Switch to module".
2. On the "CTs" section, select the "Head CT" and the "Leg/s CT".
3. On the "AI" section (if you don't see it go to "Settings" section and activate it), click "Install AI segmentation tools". You need to do this once for each Slicer you install: it installs the Python packages the AI models need (PyTorch, nnU-Net, MOOSE and FennecSeg) and downloads the DentalSegmentator model (about 230 MB) if it is not in your user folder yet. It can take a long time and download several gigabytes, and you may be asked to confirm the PyTorch installation. If it fails, close Slicer completely, open it again and click the button again. When the installation succeeds the button is disabled and the run buttons are enabled.
4. If needed, change the "Cortical bone value" of each CT (default 500). The post-processing script grows the bone segments into the neighbouring voxels brighter than this value and, on the legs, trims the darker ones at the border. Lower it if the segmented cortex is thinner than in the CT; raise it if the segment leaks into soft tissue. 5. You can choose the "Legs AI model": FennecSeg (default) or MOOSE. 
6. On the "Device" group you can choose where each AI model runs: "auto" (default) uses the GPU if PyTorch sees one and the CPU otherwise, "cuda" always uses the NVIDIA GPU ("mps", the Apple GPU, on macOS) and "cpu" always uses the CPU. If the selected GPU is not available the segmentation stops with an error instead of running slowly on the CPU.
7. Click "Run head segmentation", "Run legs segmentation" or "Run head and legs segmentation". Each one takes a few minutes on a regular computer (less with an NVIDIA GPU). It cannot be cancelled once started, and Slicer may not respond while it runs.
8. On the "Mandible Reconstruction Planning" section, you can select the segmentation where the results are saved on the mandibular and fibula segmentation selectors. **All the segments of a selected segmentation are replaced by the AI results.** If no segmentation is selected, a new one is created ("HeadSegmentation" or "LegsSegmentation") and selected for you.
9. Select the "Mandible" segment on the mandibular segment selector, and the fibula of the donor leg ("Left Fibula" or "Right Fibula") on the fibula segment selector.
10. Review both segments slice by slice and correct them as explained in steps 3 to 7 of the [manual segmentation](#segmentation-preparation-for-virtual-surgical-planning) (scissors, islands, Wrap Solidify) if needed. Then continue with the [Virtual Surgical Planning](#virtual-surgical-planning).

If the AI segmentation fails or gives a poor result, please [open an issue](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/issues/new) describing the CT (slice thickness, field of view) so we can improve it.

## Virtual Surgical Planning

1. Click the search icon on the left of the module selector and write 'BoneReconstructionPlanner'. Click "Switch to module".
2. Select the mandibular segmentation and the mandible segment; and the fibula segmentation and the fibula segment. If you are doing your first plan you can use the test data by clicking "Load test case" (the scene is cleaned before loading the test data).
3. If you have a segmentation of the fibula's vessels also select the corresponding segmentation and segment. The virtual plan can show the ending position of the fibula vessels on the neck and their visibility is controlled by the "Show vessels next to fibula and over neck" checkbox.
4. Select the donor leg: Left or Right
5. If you did the earlier steps, you should be able to click "Create 3D models". 
The fibula line will be created automatically from the fibula 3D model but you may change it if needed erasing its points and creating new ones. Try to draw the points over the fibula diaphysis.
6. If needed, double left-click inside the mandibular 3D view to maximize it. And to return to the multi-view layout, also do double left-click inside the view.
7. Click the mandibular curve point placement button and create a curve along the mandible. This will help giving the cut planes their initial position.
8. Click on the plane icon next to "Mandibular planes" and click where you want a plane. Add as many planes as needed. There will be a bone piece between every two neighboring planes. So the number of mandible planes should be the desired number of bone pieces for the reconstruction plus one. The first and the last mandible planes will be the mandible resection cuts.
9. Explore changing parameters if desired, hover the mouse over them for a descriptive tooltip to appear. After modifying them you'll need to click the "Update virtual plan" button to see changes. 
10. Click "Update virtual plan" to make the reconstruction and create the fibula cut planes. If VSP visualization is not working correctly you can try a hard-update using the button with recycle arrows next to it.
11. Move the mandible planes as desired to change the position/orientation of the cuts.
12. Click "Update virtual plan" again. And repeat as many times as needed.
If the checkbox of the "Update virtual plan" button is ticked (default) the plan reacts to plane movements and updates automatically.
13. Check the available "Visualization Options" as sometimes you need to modify the which or how much data is visible at a given moment to ease the work. You'll get explicative tooltips by hovering the mouse over each widget.
14. When you are happy with the plan, lock it with the padlock button next to the update buttons so it is not changed by accident. While the plan is locked, the mandible planes, the mandibular curve, the fibula line and the fibula segments lengths are hidden; they come back when you unlock it.
15. While locked, you can play the animation of the plan or export it as a video. The animation has two modes: schematic or realistic. Realistic mode needs the CTs to be set in their corresponding selectors. Come back to the animation section when you have finished creating the guides so they are included in the animation.

## Personalized Fibula Guide Generation

0. Go to "Fibula Surgical Guide Generation" section of BoneReconstructionPlanner. If the VSP changes, please remind all steps in this section need to be carried over again, same goes for the [Mandible Surgical Guide](#personalized-mandible-surgical-guide).
1. If "Check security margin on miter box creation" is checked, each saw-cut (and the bone it eats) will be tested to not collide with others using the "Security margin (mm)".
2. Select the fibula CT on the "Scalar volume" selector of the "Visualization Options" and press shift over some fibula piece on the corresponding 3D view. The model should be visible on the 2D slice with the corresponding color as an edge.
3. Click the place button of the "Miter box direction line" and click two points over the 2D slice of the fibula. This line sets the direction of the miterBoxes (with this you select, for example, lateral approach or posterior approach). The line should be drawn from a point that belongs to the centerline of the fibula to a point that is distal from the first one on the 2D slice of the fibula.
![Screenshot from 2025-05-02 13-45-01](https://github.com/user-attachments/assets/8df9032c-8dc2-4203-a263-5554161265f9)
As soon as the line has its two points the yellow miterBoxes appear, each one with a slit for the saw to go through. Moving the line points updates the miterBoxes (do it also after updating the virtual plan, since the miterBoxes are not updated with it).
4. Select the parameters of the miter boxes: slot width, slot length, slot height, slot wall, bigger miter box distance to fibula and clearance (this last option is inside the Settings section and it applies also to sawBoxes of the mandible). The miterBoxes are updated automatically when a parameter changes. The combination of clearance and the slot width suggested by most experienced user (@mrtig) is summarized below (more info [here](/Docs/NOTES.md#tolerance-and-slot-width)):

```
  These equations:
  - sawBoxWidth = sawBladeWidth
  - If SLA is used:
  clearanceFitPrintingTolerance = 0.25mm
  else if FDM is used:
  clearanceFitPrintingTolerance = 0.4mm
```

5. Most distal miterBox will be labelled with a "D" and the most proximal miterBox will have a label that identifies laterality ("R" for right leg, "L" for left leg). You can choose to emboss the labels or engrave them on the miterBoxes.

## Create the Fibula Guide Base
6. Set the "Guidebase thickness (mm)", "Guidebase angle" and "Guidebase margin" (hover the mouse over them for a descriptive tooltip) and click "Generate fibula guidebase". The guide base is created around the fibula segment you selected, spanning all the miterBoxes, and it is selected on the "Fibula surgical guide base" selector. Click the button again if you change these parameters or the miterBoxes.
7. Alternatively, you can make the guide base manually and select it on the "Fibula surgical guide base" selector:
   - Go to the segment editor, add a new segment and create a copy (using the copy-logical-operator) of the fibula segment, rename it to "fibGuideBase".
   - Use Hollow tool with "inside surface" option and some "shell thickness" between 3mm to 6mm. The number should be decision of the user. Usually more thickness makes the contact between the miterBoxes and the guideBase easier to achieve but sometimes the guideBase ends up too big, wasting material or being too bulky. You can solve this, using a smaller shell if you do "masked painting" in the areas that need filling. [Here is explained how to do it](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/discussions/40#discussioncomment-1607995)
   - Shape the guidebase using scissors effect. The guidebase should still be in contact with all miterBoxes after finishing this step.
   - Go to the data module and leave only the "fibGuideBase" segment visible on its segmentation, right-click it and press "Export visible segments to models".

## Finish the Fibula Surgical Guide
8. Click the place button of the screw holes "Points" and click over the fibula guide base where you want the screw-holes to be (around one point per segment). A cylinder perpendicular to the guide base appears for each point, and they are updated when you move or delete points. "Radius (mm)" sets the radius of the cylinders.
9. Congratulations: You are ready to execute boolean operations to create the guide. Click on "Create fibula surgical guide". The guide is shown alone: while "Guide visible" is checked, its elements (miterBoxes, guide base, screw-hole cylinders and labels) and their markups (screw-hole points and miter box direction line) are hidden and they can't be modified. Uncheck "Guide visible" to see and edit them again. The guide is named "FibulaSurgicalGuidePrototype". If you click this button again after you did some changes to the plan (e.g. changed miterBoxes position) a new prototype will be created ("FibulaSurgicalGuidePrototype_1", "FibulaSurgicalGuidePrototype_2", etc).
10. (Infrequently needed) If boolean operations fail or there is a software crash in the step above, then shift by 0.1mm the virtual plan (i.e. "Initial space"), update the virtual plan, update the miterBoxes (e.g. moving a point of the "Miter box direction line") and execute the boolean operations again.

## Personalized Mandible Surgical Guide

This part of the workflow has some similarities with the fibula guide creation. On the "Mandible Surgical Guide Generation" section:
- Set the parameters of the saw boxes (the clearance of the Settings section also applies to them) and click "Create mandible resection boxes". There will be one sawBox per resection cut: two with "Segmental Mandibulectomy" and one with "Hemimandibulectomy".
- Each sawBox will have a label that indicates its side ("R" for right, "L" for left). You can choose to emboss the labels or engrave them on the sawBoxes.
- The sawBoxes are movable and you should only move them inside the cut plane, to correct automatic mispositioning.
- By default ("Use guide bases from curves" checked) the guide bases are made from curves: click the place button of "Left side base" and "Right side base" and draw a closed curve over the mandible surface next to each resection cut. Each guidebase covers the mandible surface enclosed by its curve, "Guidebase thickness (mm)" thick and "Guidebase margin (mm)" away from the bone. "Guidebases domain" chooses how it is made: "Voxels" (default) computes it on a labelmap, with the thickness measured perpendicular to the bone and the rim following the curve, so it never self-intersects; "Triangles" (the method of earlier versions) extrudes the enclosed mandible surface along its average normal, which may self-intersect on steep bone. With "Hemimandibulectomy" you just need the guide base of the remaining side.
- Alternatively, uncheck "Use guide bases from curves" and select a segmented guide base model on the "Mandible surgical guide bases" selector. If you are doing a "Segmental Mandibulectomy", you need to segment two guide bases, one for each planar cut, and copy them together to the same segment. Then export them as a unique model as explained on the earlier section.
- Optionally, with "Segmental Mandibulectomy", you could create a bridge between both mandible guidebases to achieve a rigid connection between them when the mandible surgical guide is finished: click the place button of "Mandible bridge" and click the pass-by points of the bridge. "Radius (mm)" sets its thickness. If you created the VSP with "Hemimandibulectomy" mode the bridge is not needed nor allowed.
- Click the place button of the screw holes "Points" and click over the guide bases where you want the screw-holes to be. The cylinders appear automatically.
- Click "Create mandible surgical guide". The guide is named "MandibleSurgicalGuidePrototype" (and "MandibleSurgicalGuidePrototype_1", etc, if you click the button again). As with the fibula guide, while "Guide visible" is checked its elements (sawBoxes, guide bases, bridge and screw-hole cylinders) and their markups (screw-hole points, bridge curve and guide base curves) are hidden and they can't be modified. Uncheck "Guide visible" to see and edit them again.

## Mandible Reconstruction Simulation
This maybe useful for users that want to prebend plates with a 3D printed model.
1. Do a [Virtual Surgical Plan](#virtual-surgical-planning)
2. Optionally, you can add an inter-condylar beam to the reconstruction for more rigidity. Click the place button of "Create beam" and click over both condyles. Make the beam thicker or thinner with the "+" and "-" buttons, and show or hide it with the eye button.
3. Click the "Create neomandible" button. The beam is included if you created it. Show or hide the neomandible with the eye button next to it. While the neomandible is visible, the models it is made from (the transformed fibula pieces, the resected mandible and the beam) are hidden, and neither the beam nor the virtual surgical plan can be modified, so the beam line, the mandible planes, the mandibular curve and the fibula line are hidden too. Hide the neomandible to edit them again.
![Screenshot from 2025-05-02 16-01-49](https://github.com/user-attachments/assets/7e9416be-1df4-49b2-a118-b1ea95e50597)

## Export the planning outputs
- On the "Save and Export" section, click "Export surgical guides and neomandible as STL files" and choose a folder. The latest fibula surgical guide, the latest mandible surgical guide and the neomandible are saved there as ".stl" files (the format used for 3D printers), named after their models (e.g. "FibulaSurgicalGuidePrototype_2.stl"). The ones you have not created yet are skipped, and you are asked before files with the same name are overwritten.
- Alternatively, you can [export](https://slicer.readthedocs.io/en/latest/user_guide/data_loading_and_saving.html#export-data) any of these 3D models by yourself. Remember to select the ".stl" export format.

## Visualization options

On Virtual Surgical Planning, you can use the "Lights rendering" setting to make the 3D visualizations nicer. Try "MultiLamp and Shadows", if you don't like it, you can always go back to "Lamp" default setting.
<img src="BoneReconstructionPlanner/Resources/Pictures/screenshotNicerRendering.png"/>

# User contact and feedback

Fell free to open an [issue](https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/issues/new) (or [report here](https://discourse.slicer.org/t/how-to-design-3d-printed-surgical-guide-for-mandible-reconstruction/19754/11)) if you find the instructions or the videotutorial inaccurate, or if you need help finishing the workflow

## Contact
_bone (dot) reconstruction (dot) planner (at) gmail (dot) com_

# License
- <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/" >BoneReconstructionPlanner</a> is licensed under the <a href="https://github.com/SlicerIGT/SlicerBoneReconstructionPlanner/blob/main/LICENSE" >BSD 3-Clause license</a> (commercial-use friendly).
-  <a href="https://gitlab.kitware.com/vtk/meshing/SlicerVESPA/" >VESPA</a> extension binaries are derived from <a href="https://github.com/CGAL/cgal/blob/main/Installation/LICENSE.GPL" > CGAL code which is GPLv3-licensed</a> and not distributed by this extension itself. Use optionally.