#
#   helperFunctions.py: Stores functions used on multiple modules of this extension
#

from __main__ import vtk, slicer, qt
import numpy as np
import functools
import logging
import os
import sys
from importlib.machinery import ExtensionFileLoader, PathFinder

# MOOSE installs python-gdcm (through dicom2nifti) and "import pydicom" imports it. Its GDCM libraries have the same
# symbols as the GDCM libraries of Slicer (from ITK). On Linux they use the symbols of the libraries that were loaded
# first, the ones of Slicer, so some static objects are destroyed twice and Slicer crashes at exit with
# "double free or corruption". RTLD_DEEPBIND makes the libraries of python-gdcm use their own symbols.
# It does not exist on Windows and macOS, where each library already uses its own symbols
class GDCMLoaderWithItsOwnSymbols(ExtensionFileLoader):
  def create_module(self, spec):
    originalFlags = sys.getdlopenflags()
    sys.setdlopenflags(originalFlags | os.RTLD_DEEPBIND)
    try:
      return super().create_module(spec)
    finally:
      sys.setdlopenflags(originalFlags)

class GDCMFinderWithItsOwnSymbols:
  def find_spec(self, fullname, path=None, target=None):
    if fullname != "_gdcm._gdcmswig":
      return None
    spec = PathFinder.find_spec(fullname, path, target)
    if spec is not None and isinstance(spec.loader, ExtensionFileLoader):
      spec.loader = GDCMLoaderWithItsOwnSymbols(spec.loader.name, spec.loader.path)
    return spec

def makePythonGDCMUseItsOwnSymbols():
  # It has to be called before gdcm is imported
  if not hasattr(os, "RTLD_DEEPBIND"):
    return
  # The class is compared by name because reloading the module creates it again
  isFinderAlreadyAdded = any(
    type(finder).__name__ == GDCMFinderWithItsOwnSymbols.__name__ for finder in sys.meta_path
  )
  if not isFinderAlreadyAdded:
    sys.meta_path.insert(0, GDCMFinderWithItsOwnSymbols())

def getIntersectionBetweenModelAnd1Plane(modelNode,planeNode,intersectionModel):
  plane = vtk.vtkPlane()
  origin = [0,0,0]
  normal = [0,0,0]
  planeNode.GetOrigin(origin)
  planeNode.GetNormal(normal)
  plane.SetOrigin(origin)
  plane.SetNormal(normal)

  cutter = vtk.vtkCutter()
  cutter.SetInputData(modelNode.GetPolyData())
  cutter.SetCutFunction(plane)
  cutter.Update()

  intersectionModel.SetAndObservePolyData(cutter.GetOutput())

def getOuterLoopAtPlaneOriginOfIntersectionBetweenModelAnd1Plane(modelNode,planeNode,intersectionModel):
  origin = [0,0,0]
  normal = [0,0,0]
  planeNode.GetOrigin(origin)
  planeNode.GetNormal(normal)
  getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(modelNode, normal, origin, intersectionModel)

  outerLoopPolyData = getOuterLoopAtPointFromIntersectionPolyData(intersectionModel.GetPolyData(),origin,normal)

  intersectionModel.SetAndObservePolyData(outerLoopPolyData)

def getOuterLoopAtPointFromIntersectionPolyData(polyData, point, normal):
  # The intersection of a bone with a plane can have several loops:
  #   - the outer loop of the bone section at the point and, if the bone model is hollow, its inner loops
  #   - the loops of other parts of the bone that the plane also goes through (e.g. the other side of the mandible arch)
  # The outer loop of the bone section at the point is:
  #   - if the point is inside some loops, the outermost of them. These loops are nested because they all contain the point
  #     and the loops of an intersection do not cross each other
  #   - if the point is outside every loop, the nearest loop. To reach an inner loop from the point you cross its outer loop first
  loopsList = getLoopsFromIntersectionPolyData(polyData)
  if len(loopsList) == 0:
    return vtk.vtkPolyData()

  unitNormal = np.array(normal, dtype=float)/np.linalg.norm(normal)
  axisU = [0,0,0]
  axisV = [0,0,0]
  vtk.vtkMath.Perpendiculars(unitNormal, axisU, axisV, 0)

  loopsAroundPointList = [
    loop for loop in loopsList
    if isPointInsideLoopOverPlane(point, loop, axisU, axisV)
  ]
  for loop in loopsAroundPointList:
    isLoopInsideOtherLoopAroundPoint = any(
      isPointInsideLoopOverPlane(loop.GetPoint(0), otherLoop, axisU, axisV)
      for otherLoop in loopsAroundPointList
      if otherLoop is not loop
    )
    if not isLoopInsideOtherLoopAroundPoint:
      return loop

  distancesFromPointToLoopsList = [getDistanceFromPointToLoop(point, loop) for loop in loopsList]
  return loopsList[int(np.argmin(distancesFromPointToLoopsList))]

def getLoopsFromIntersectionPolyData(polyData):
  connectivityFilter = vtk.vtkPolyDataConnectivityFilter()
  connectivityFilter.SetInputData(polyData)
  connectivityFilter.SetExtractionModeToAllRegions()
  connectivityFilter.Update()
  numberOfLoops = connectivityFilter.GetNumberOfExtractedRegions()

  loopsList = []
  for loopId in range(numberOfLoops):
    loopExtractor = vtk.vtkPolyDataConnectivityFilter()
    loopExtractor.SetInputData(polyData)
    loopExtractor.SetExtractionModeToSpecifiedRegions()
    loopExtractor.AddSpecifiedRegion(loopId)
    # the connectivity filter visits every region to number them, so its output keeps the points of all the loops
    #   and only the lines of the specified one: remove the points that its lines do not use (and do not merge any point)
    unusedPointsRemover = vtk.vtkCleanPolyData()
    unusedPointsRemover.SetInputConnection(loopExtractor.GetOutputPort())
    unusedPointsRemover.PointMergingOff()
    unusedPointsRemover.Update()
    loopPolyData = vtk.vtkPolyData()
    loopPolyData.DeepCopy(unusedPointsRemover.GetOutput())
    if loopPolyData.GetNumberOfPoints() > 1 and loopPolyData.GetNumberOfLines() > 0:
      loopsList.append(loopPolyData)

  return loopsList

def getSegmentsOfLoop(loopPolyData):
  from vtk.util.numpy_support import vtk_to_numpy
  points = vtk_to_numpy(loopPolyData.GetPoints().GetData()).astype(float)
  lines = loopPolyData.GetLines()
  connectivity = vtk_to_numpy(lines.GetConnectivityArray())
  offsets = vtk_to_numpy(lines.GetOffsetsArray())
  # a segment starts at every point of a line except at its last one
  isLastPointOfLine = np.zeros(len(connectivity), dtype=bool)
  isLastPointOfLine[offsets[1:] - 1] = True
  segmentStartIndices = np.flatnonzero(~isLastPointOfLine)
  return points[connectivity[segmentStartIndices]], points[connectivity[segmentStartIndices + 1]]

def isPointInsideLoopOverPlane(point, loopPolyData, axisU, axisV):
  # crossing number test over the plane of the loop: the point is inside the loop
  #   if the ray from the point along axisU crosses the loop an odd number of times
  segmentStartPoints, segmentEndPoints = getSegmentsOfLoop(loopPolyData)
  axesUVMatrix = np.array([axisU, axisV], dtype=float).T
  segmentStartPointsUV = (segmentStartPoints - np.array(point, dtype=float)) @ axesUVMatrix
  segmentEndPointsUV = (segmentEndPoints - np.array(point, dtype=float)) @ axesUVMatrix
  # segments that go from one side of the line of the ray to the other one,
  #   a segment end over the line counts as below it so a ray through a loop point counts one crossing
  isSegmentCrossingLineOfRay = (segmentStartPointsUV[:,1] > 0) != (segmentEndPointsUV[:,1] > 0)
  crossingStartPointsUV = segmentStartPointsUV[isSegmentCrossingLineOfRay]
  crossingEndPointsUV = segmentEndPointsUV[isSegmentCrossingLineOfRay]
  crossingPositionsU = (
    crossingStartPointsUV[:,0]
    - crossingStartPointsUV[:,1]*(crossingEndPointsUV[:,0] - crossingStartPointsUV[:,0])/(crossingEndPointsUV[:,1] - crossingStartPointsUV[:,1])
  )
  return bool(np.count_nonzero(crossingPositionsU > 0) % 2 == 1)

def getDistanceFromPointToLoop(point, loopPolyData):
  segmentStartPoints, segmentEndPoints = getSegmentsOfLoop(loopPolyData)
  point = np.array(point, dtype=float)
  segmentVectors = segmentEndPoints - segmentStartPoints
  squaredSegmentLengths = np.sum(segmentVectors**2, axis=1)
  # position of the closest point over each segment, the closest point of a zero length segment is its start point
  closestPointPositions = np.divide(
    np.sum((point - segmentStartPoints)*segmentVectors, axis=1),
    squaredSegmentLengths,
    out=np.zeros(len(squaredSegmentLengths)),
    where=squaredSegmentLengths > 0
  )
  closestPointPositions = np.clip(closestPointPositions, 0, 1)
  closestPoints = segmentStartPoints + closestPointPositions[:,np.newaxis]*segmentVectors
  return float(np.min(np.linalg.norm(closestPoints - point, axis=1)))

def getIntersectionBetweenModelAnd1PlaneWithNormalAndOrigin(modelNode,normal,origin,intersectionModel):
  plane = vtk.vtkPlane()
  plane.SetOrigin(origin)
  plane.SetNormal(normal)

  cutter = vtk.vtkCutter()
  cutter.SetInputData(modelNode.GetPolyData())
  cutter.SetCutFunction(plane)
  cutter.Update()

  intersectionModel.SetAndObservePolyData(cutter.GetOutput())

def getCutHalfBetweenModelAnd1PlaneWithNormalAndOrigin(modelNode,normal,origin,intersectionModel):
  plane = vtk.vtkPlane()
  plane.SetOrigin(origin)
  plane.SetNormal(normal)

  clipper = vtk.vtkClipPolyData()
  clipper.SetInputData(modelNode.GetPolyData())
  clipper.SetClipFunction(plane)
  clipper.Update()

  intersectionModel.SetAndObservePolyData(clipper.GetOutput())

def getIntersectionBetweenModelAnd1TransformedPlane(modelNode,transform,planeNode,intersectionModel):
  plane = vtk.vtkPlane()
  origin = [0,0,0]
  normal = [0,0,0]
  planeNode.GetOrigin(origin)
  planeNode.GetNormal(normal)

  if transform.IsA("vtkMatrix4x4"):
    transformedOrigin = [0,0,0,0]
    transformedNormal = [0,0,0,0]
    transform.MultiplyPoint(np.append(origin,1.0),transformedOrigin)
    transformedOrigin = transformedOrigin[0:3]
    transform.MultiplyPoint(np.append(normal,0.0),transformedNormal)
    transformedNormal = transformedNormal[0:3]
  else:
    transformedOrigin = [0,0,0]
    transformedNormal = [0,0,0]
    transform.TransformPoint(origin,transformedOrigin)
    transform.TransformNormal(normal,transformedNormal)
  
  plane.SetOrigin(transformedOrigin)
  plane.SetNormal(transformedNormal)

  cutter = vtk.vtkCutter()
  cutter.SetInputData(modelNode.GetPolyData())
  cutter.SetCutFunction(plane)
  cutter.Update()

  intersectionModel.SetAndObservePolyData(cutter.GetOutput())

def getAverageNormalFromModel(model):
  if model.GetMesh().GetPoints() is None:
    return None
  
  pointsOfModel = slicer.util.arrayFromModelPoints(model)
  normalsOfModel = slicer.util.arrayFromModelPointData(model, 'Normals')
  modelMesh = model.GetMesh()

  averageNormal = np.array([0,0,0])
  for pointID in range(len(pointsOfModel)):
    normalAtPointID = normalsOfModel[pointID]
    averageNormal = averageNormal + normalAtPointID
  
  averageNormal = averageNormal/len(pointsOfModel)

  return averageNormal

def getAverageNormalFromModelPoint(model,point):
  normalsOfModel = slicer.util.arrayFromModelPointData(model, 'Normals')
  
  modelMesh = model.GetMesh()
  pointID = modelMesh.FindPoint(point)
  normalAtPointID = normalsOfModel[pointID]

  cylinder = vtk.vtkCylinder()
  cylinder.SetRadius(3)
  cylinder.SetCenter(point)
  cylinder.SetAxis(normalAtPointID)

  clipper = vtk.vtkClipPolyData()
  clipper.SetInputData(model.GetPolyData())
  clipper.InsideOutOn()
  clipper.SetClipFunction(cylinder)
  clipper.Update()

  connectivityFilter = vtk.vtkConnectivityFilter()
  connectivityFilter.SetInputData(clipper.GetOutput())
  connectivityFilter.SetClosestPoint(point)
  connectivityFilter.SetExtractionModeToClosestPointRegion()
  connectivityFilter.Update()

  cylinderIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','cylinderIntersection')
  cylinderIntersectionModel.CreateDefaultDisplayNodes()
  cylinderIntersectionModel.SetAndObservePolyData(
    calculateNormals(connectivityFilter.GetOutput())
  )

  averageNormal = getAverageNormalFromModel(cylinderIntersectionModel)

  slicer.mrmlScene.RemoveNode(cylinderIntersectionModel)

  if averageNormal is None:
    return None

  if vtk.vtkMath.Dot(averageNormal, normalAtPointID) < 0:
    averageNormal *= -1

  return averageNormal

def getAverageNormalFromModelPoint2(model,point):
  cropRadius = 2
  geodesicCropRadius = cropRadius*2

  normalsOfModel = slicer.util.arrayFromModelPointData(model, 'Normals')
  
  modelMesh = model.GetMesh()
  pointID = modelMesh.FindPoint(point)
  normalAtPointID = normalsOfModel[pointID]

  geodesicCroppedModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','geodesicCroppedModel')
  geodesicCroppedModel.CreateDefaultDisplayNodes()

  auxiliarFiducial = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLMarkupsFiducialNode','auxiliarGeodesicCropFiducial')
  auxiliarFiducial.CreateDefaultDisplayNodes()
  auxiliarFiducial.AddControlPoint(point)

  dynamicModelerNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLDynamicModelerNode")
  dynamicModelerNode.SetToolName("Select by points")
  dynamicModelerNode.SetNodeReferenceID("SelectByPoints.InputModel", model.GetID())
  dynamicModelerNode.SetNodeReferenceID("SelectByPoints.InputFiducial", auxiliarFiducial.GetID())
  dynamicModelerNode.SetNodeReferenceID("SelectByPoints.SelectedFacesModel", geodesicCroppedModel.GetID())
  dynamicModelerNode.SetAttribute("SelectionDistance",str(geodesicCropRadius))
  dynamicModelerNode.SetAttribute("SelectionAlgorithm","SphereRadius")

  slicer.modules.dynamicmodeler.logic().RunDynamicModelerTool(dynamicModelerNode)

  cylinder = vtk.vtkCylinder()
  cylinder.SetRadius(cropRadius)
  cylinder.SetCenter(point)
  cylinder.SetAxis(normalAtPointID)

  clipper = vtk.vtkClipPolyData()
  clipper.SetInputData(geodesicCroppedModel.GetPolyData())
  clipper.InsideOutOn()
  clipper.SetClipFunction(cylinder)
  clipper.Update()

  connectivityFilter = vtk.vtkConnectivityFilter()
  connectivityFilter.SetInputData(clipper.GetOutput())
  connectivityFilter.SetClosestPoint(point)
  connectivityFilter.SetExtractionModeToClosestPointRegion()
  connectivityFilter.Update()

  cylinderIntersectionModel = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLModelNode','cylinderIntersection')
  cylinderIntersectionModel.CreateDefaultDisplayNodes()
  cylinderIntersectionModel.SetAndObservePolyData(
    calculateNormals(connectivityFilter.GetOutput())
  )

  averageNormal = getAverageNormalFromModel(cylinderIntersectionModel)

  slicer.mrmlScene.RemoveNode(geodesicCroppedModel)
  slicer.mrmlScene.RemoveNode(auxiliarFiducial)
  slicer.mrmlScene.RemoveNode(dynamicModelerNode)
  slicer.mrmlScene.RemoveNode(cylinderIntersectionModel)

  if averageNormal is None:
    return None

  if vtk.vtkMath.Dot(averageNormal, normalAtPointID) < 0:
    averageNormal *= -1

  return averageNormal


def getClosestModelPointToPosition(model,position):
  pointsLocator = vtk.vtkPointLocator()
  pointsLocator.SetDataSet(model.GetPolyData())
  pointsLocator.BuildLocator()
  
  pointIDOfClosestPoint = pointsLocator.FindClosestPoint(position)
  result = np.array(model.GetPolyData().GetPoints().GetPoint(pointIDOfClosestPoint))
  return result

def getCentroid(model):
  try:
    pd = model.GetPolyData().GetPoints().GetData()
  except:
    return None
  from vtk.util.numpy_support import vtk_to_numpy
  return np.average(vtk_to_numpy(pd), axis=0)

def getPointOfATwoPointsModelThatMakesLineDirectionSimilarToVector(twoPointsModel,vector):
  pointsData = twoPointsModel.GetPolyData().GetPoints().GetData()
  from vtk.util.numpy_support import vtk_to_numpy

  points = vtk_to_numpy(pointsData)

  pointsVector = (points[1]-points[0])/np.linalg.norm(points[1]-points[0])

  if vtk.vtkMath.Dot(pointsVector, vector) > 0:
    return points[1]
  else:
    return points[0]

def nearestPointOverLineWithTheVectorDirection(pointsModel, vector):
  """
  Given array1 and array2 of 3D points in numpy, 
  create a matrix from substracting every ith point in array1 
  to every jth point in array2
  

  """
  pointsData = pointsModel.GetPolyData().GetPoints().GetData()
  from vtk.util.numpy_support import vtk_to_numpy
  points = vtk_to_numpy(pointsData)

  # result[i, j] = array1[i] - array2[j], shape: (N, M, 3)
  result = points[:, np.newaxis, :] - points[np.newaxis, :, :]
  
  unitVector = vector/np.linalg.norm(vector)
  
  dots = np.dot(result, unitVector)

  # find the ith and jth that maximize the dot product
  maxDotIndex = np.unravel_index(np.argmax(dots), dots.shape)
  # return points[maxDotIndex[0]], points[maxDotIndex[1]]

  return points[maxDotIndex[0]]

def projectBoxesOverFibulaLine(boxesModelsList, fibulaLineMarkup):
  #fibulaLine = vtk.vtkLine()
  startPoint = np.zeros(3)
  endPoint = np.zeros(3)
  fibulaLineMarkup.GetNthControlPointPosition(0, startPoint)
  fibulaLineMarkup.GetNthControlPointPosition(1, endPoint)
  fibulaLineDirection = endPoint - startPoint
  fibulaLineDirection = fibulaLineDirection/np.linalg.norm(fibulaLineDirection)
  fibulaLineCenter = (startPoint + endPoint)/2

  startingBox = boxesModelsList[0]
  endingBox = boxesModelsList[-1]

  projectedPointsOfStartingBoxPoints = projectPolyDataPointsOntoLine(
    startingBox.GetPolyData(), 
    startPoint, 
    endPoint
  )
  projectedPointsOfEndingBoxPoints = projectPolyDataPointsOntoLine(
    endingBox.GetPolyData(), 
    startPoint, 
    endPoint
  )

  return projectedPointsOfStartingBoxPoints, projectedPointsOfEndingBoxPoints

def getMostDistantPoints(points1, points2):
  # using math to get the two most distant points between projectedPointsOfStartingBoxPoints and projectedPointsOfEndingBoxPoints
  maxDistance = -1
  for i in range(points1.GetNumberOfPoints()):
    pointOfStartingBox = points1.GetPoint(i)
    for j in range(points2.GetNumberOfPoints()):
      pointOfEndingBox = points2.GetPoint(j)
      distance = np.linalg.norm(np.array(pointOfStartingBox)-np.array(pointOfEndingBox))
      if distance > maxDistance:
        maxDistance = distance
        furthestPointOfStartingBox = pointOfStartingBox
        furthestPointOfEndingBox = pointOfEndingBox 
  
  return furthestPointOfStartingBox, furthestPointOfEndingBox

def projectPolyDataPointsOntoLine(polyData, p1, p2):
  """
  Projects each point of polyData onto the infinite line defined by p1->p2.
  Returns a new vtkPoints with the projected positions.
  """
  projectedPoints = vtk.vtkPoints()
  projectedPoints.SetNumberOfPoints(polyData.GetNumberOfPoints())

  p1, p2 = np.array(p1), np.array(p2)
  d = p2 - p1
  for i in range(polyData.GetNumberOfPoints()):
      p = np.array(polyData.GetPoint(i))
      t = np.dot(p - p1, d) / np.dot(d, d)   # no clamping
      projectedPoints.SetPoint(i, p1 + t * d)

  return projectedPoints

def getLineNorm(line):
  lineStartPos = np.array([0,0,0])
  lineEndPos = np.array([0,0,0])
  line.GetNthControlPointPosition(0, lineStartPos)
  line.GetNthControlPointPosition(1, lineEndPos)
  return np.linalg.norm(lineEndPos-lineStartPos)

def createBox(X, Y, Z, name, defaultVisible = True, highResolution = True):
  miterBox = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
  miterBox.SetName(slicer.mrmlScene.GetUniqueNameByString(name))
  miterBox.CreateDefaultDisplayNodes()
  miterBox.GetDisplayNode().SetVisibility(defaultVisible)
  miterBox.GetDisplayNode().SetInterpolation(slicer.vtkMRMLModelDisplayNode.FlatInterpolation)
  #
  miterBoxSource = vtk.vtkCubeSource()
  miterBoxSource.SetXLength(X)
  miterBoxSource.SetYLength(Y)
  miterBoxSource.SetZLength(Z)
  triangleFilter = vtk.vtkTriangleFilter()
  triangleFilter.SetInputConnection(miterBoxSource.GetOutputPort())
  #
  maximumEdgeLengthMm = 1
  adaptiveSubdivisionFilter = vtk.vtkAdaptiveSubdivisionFilter()
  adaptiveSubdivisionFilter.SetInputConnection(triangleFilter.GetOutputPort())
  adaptiveSubdivisionFilter.SetMaximumEdgeLength(maximumEdgeLengthMm)
  adaptiveSubdivisionFilter.SetMaximumTriangleArea(adaptiveSubdivisionFilter.GetMaximumTriangleAreaMaxValue()) # set to infinity
  #
  if highResolution:
    miterBox.SetPolyDataConnection(adaptiveSubdivisionFilter.GetOutputPort())
  else:
    miterBox.SetPolyDataConnection(triangleFilter.GetOutputPort())

  rectanglet = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
  rectanglet.SetName(slicer.mrmlScene.GetUniqueNameByString(name + "_rectanglet"))
  rectanglet.CreateDefaultDisplayNodes()
  rectanglet.GetDisplayNode().SetVisibility(False)
  plane = vtk.vtkPlaneSource()
  plane.SetXResolution(1)
  plane.SetYResolution(1)
  plane.SetOrigin(-X/2, -Y/2, -Z/2) # first corner
  plane.SetPoint1(X/2, -Y/2, -Z/2) # second corner in x direction
  plane.SetPoint2(-X/2, -Y/2, Z/2) # third corner in z direction
  plane.Update()
  rectanglet.SetAndObservePolyData(plane.GetOutput())
  
  return miterBox, rectanglet

def createCylinder(name,R,H=50):
  cylinder = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
  cylinder.SetName(slicer.mrmlScene.GetUniqueNameByString(name))
  cylinder.CreateDefaultDisplayNodes()
  #
  lineSource = vtk.vtkLineSource()
  lineSource.SetPoint1(0, 0, H/2)
  lineSource.SetPoint2(0, 0, -H/2)
  lineSource.SetUseRegularRefinement(True)
  lineSource.SetResolution(H)
  #
  tubeFilter = vtk.vtkTubeFilter()
  tubeFilter.SetInputConnection(lineSource.GetOutputPort())
  tubeFilter.SetRadius(R)
  tubeFilter.SetNumberOfSides(50)
  tubeFilter.CappingOn()
  #
  triangleFilter = vtk.vtkTriangleFilter()
  triangleFilter.SetInputConnection(tubeFilter.GetOutputPort())
  # make strips valid
  triangleFilter.PassLinesOff()
  #
  normalsFilter = vtk.vtkPolyDataNormals()
  normalsFilter.SetInputConnection(triangleFilter.GetOutputPort())
  #
  #cylinder.SetPolyDataConnection(triangleFilter.GetOutputPort())
  cylinder.SetPolyDataConnection(normalsFilter.GetOutputPort())
  cylinder.SetAttribute('radius',str(R))
  cylinder.SetAttribute('height',str(H))
  return cylinder

def getBestFittingPlaneNormalFromPoints(points):
  """Code: https://math.stackexchange.com/questions/99299/best-fitting-plane-given-a-set-of-points"""
  #convert points to form [Xdata,Ydata,Zdata]
  points = np.array(points).T
  
  # now find the best-fitting plane for the test points
  # subtract out the centroid and take the SVD
  svd = np.linalg.svd(points - np.mean(points, axis=1, keepdims=True))

  # Extract the left singular vectors
  left = svd[0]

  # the corresponding left singular vector is the normal vector of the best-fitting plane
  return left[:, -1]

def getSegmentStatistics(segmentID, segmentationNode):
  import SegmentStatistics

  segStatLogic = SegmentStatistics.SegmentStatisticsLogic()
  segStatLogic.getParameterNode().SetParameter("Segmentation", segmentationNode.GetID())
  # by default only visible segments are computed, so a hidden segment would have no statistics
  segStatLogic.getParameterNode().SetParameter("visibleSegmentsOnly", "False")
  segStatLogic.getParameterNode().SetParameter("LabelmapSegmentStatisticsPlugin.enabled", "True")
  segStatLogic.getParameterNode().SetParameter("ScalarVolumeSegmentStatisticsPlugin.enabled", "False")
  segStatLogic.getParameterNode().SetParameter("ClosedSurfaceSegmentStatisticsPlugin.enabled", "False")
  segStatLogic.getParameterNode().SetParameter("LabelmapSegmentStatisticsPlugin.obb_origin_ras.enabled", "True")
  segStatLogic.getParameterNode().SetParameter("LabelmapSegmentStatisticsPlugin.obb_diameter_mm.enabled", "True")
  segStatLogic.getParameterNode().SetParameter("LabelmapSegmentStatisticsPlugin.principal_axis_z.enabled", "True")
  segStatLogic.computeStatistics()
  stats = segStatLogic.getStatistics()

  import numpy as np
  obbOrigin = np.array(stats[segmentID, "LabelmapSegmentStatisticsPlugin.obb_origin_ras"])
  obbDiameters = np.array(stats[segmentID, "LabelmapSegmentStatisticsPlugin.obb_diameter_mm"])
  principalZAxis = np.array(stats[segmentID, "LabelmapSegmentStatisticsPlugin.principal_axis_z"])
  return obbOrigin, obbDiameters, principalZAxis

def calculateSurfaceArea(polydata):
  triangleFilter = vtk.vtkTriangleFilter()
  triangleFilter.SetInputData(polydata)
  triangleFilter.SetPassLines(0)
  triangleFilter.Update()
  
  massProperties = vtk.vtkMassProperties()
  massProperties.SetInputData(triangleFilter.GetOutput())
  return massProperties.GetSurfaceArea()

def calculateNormals(polydata,flip=False):
  normalsFilter = vtk.vtkPolyDataNormals()
  normalsFilter.SetInputData(polydata)
  normalsFilter.AutoOrientNormalsOn()
  if flip:
    normalsFilter.FlipNormalsOn()
  normalsFilter.Update()
  return normalsFilter.GetOutput()

def getIntersectionPointsOfEachModelByMode(intersectionA,intersectionB,measurementMode):
  lineStartPos = getCentroid(intersectionA)
  lineEndPos = getCentroid(intersectionB)

  if measurementMode == "center2center":
    return lineStartPos, lineEndPos
  
  directionLine = lineEndPos-lineStartPos
  directionLine = directionLine/np.linalg.norm(directionLine)

  intersectionAPoints = slicer.util.arrayFromModelPoints(intersectionA)
  intersectionBPoints = slicer.util.arrayFromModelPoints(intersectionB)

  # vectors from each point of A (rows) to each point of B (columns)
  vectorsFromAToB = intersectionBPoints[np.newaxis,:,:] - intersectionAPoints[:,np.newaxis,:]
  distancesFromAToB = np.linalg.norm(vectorsFromAToB, axis=2)
  directionSimilarities = (vectorsFromAToB/distancesFromAToB[:,:,np.newaxis]) @ directionLine

  # match each point of A with the point of B in the direction most similar to the line, the first one if there are ties
  matchedPointsOfBIndices = np.argmax(directionSimilarities, axis=1)
  matchedPointsDistances = distancesFromAToB[np.arange(len(intersectionAPoints)), matchedPointsOfBIndices]

  if measurementMode == "proximal2proximal":
    # the first pair with the minimum distance
    pointOfAIndex = np.argmin(matchedPointsDistances)
  elif measurementMode == "distal2distal":
    # the last pair with the maximum distance
    pointOfAIndex = len(matchedPointsDistances) - 1 - np.argmax(matchedPointsDistances[::-1])
  else:
    return None

  return intersectionAPoints[pointOfAIndex], intersectionBPoints[matchedPointsOfBIndices[pointOfAIndex]]
  
class combineModelsRobustLogic:
  """
  Boolean operations between model nodes with the CombineModels module (SlicerSandbox)
  that fall back to the next installed backend when one fails.
  """

  def getInstalledBackends():
    """
    Return the backends installed in this Slicer, in order of priority: kigumi (exact),
    CGAL (only if the VESPA extension is installed) and vtkbool (floating-point).
    """
    import CombineModels
    return CombineModels.CombineModelsLogic.availableBackends()

  def makeBooleanOperation(
      inputModelA,
      inputModelB,
      outputModel,
      operation,
      backend = "kigumi"
    ):
    """
    Run the processing algorithm.
    Can be used without GUI widget.
    Runs the selected backend first. If it is not installed or it fails, the other
    installed backends are tried in order of priority (see getInstalledBackends()).
    :param inputModelA: first input model node
    :param inputModelB: second input model node
    :param outputModel: result model node, it may be one of the input models
    :param operation: union, intersection, difference, difference2
    :param backend: kigumi, CGAL or vtkbool (empty to follow the order of priority)
    """
    import CombineModels
    logic = CombineModels.CombineModelsLogic()
    backends = combineModelsRobustLogic.getBackendsInOrderOfFallback(backend)

    # The output model may be one of the inputs, so keep its polydata to undo failed attempts
    originalOutputPolyData = outputModel.GetPolyData()
    for backendIndex, currentBackend in enumerate(backends):
      try:
        logic.process(
          inputModelA,
          inputModelB,
          outputModel,
          operation,
          numberOfRetries = 5,
          randomTranslationMagnitude = 3,
          triangulateInputs = False,
          backend = currentBackend
        )
        return
      except Exception as e:
        if backendIndex == len(backends) - 1:
          raise
        logging.exception(
          f"{currentBackend} boolean operation failed, falling back to {backends[backendIndex+1]}: "
          + str(e))
        outputModel.SetAndObservePolyData(originalOutputPolyData)

  def makeMultiStepBooleanOperation(
      inputModels,
      operations,
      outputModel,
      backend = "kigumi"
    ):
    """
    Combine several models in order: the result is
    (((inputModels[0] operations[0] inputModels[1]) operations[1] inputModels[2]) ...).
    If kigumi is the backend that runs first, all the steps are computed at once by the
    vtkKigumiBooleanSequenceFilter of the CombineModels module, which keeps intermediate
    results exact and only rounds the final one. Otherwise, or if that fails, the steps
    are run one by one with makeBooleanOperation(), which falls back to the other
    installed backends.
    :param inputModels: list of input model nodes, the first one may be outputModel
    :param operations: list of len(inputModels)-1 operations, each of them union, intersection,
      difference (result of the previous steps minus the model) or difference2 (the model
      minus the result). Without operations, outputModel is left unchanged
    :param outputModel: result model node
    :param backend: kigumi, CGAL or vtkbool (empty to follow the order of priority)
    """
    if len(operations) != len(inputModels) - 1:
      raise ValueError(
        f"Expected {len(inputModels) - 1} operations for {len(inputModels)} input models, got {len(operations)}")
    if not operations:
      return

    backends = combineModelsRobustLogic.getBackendsInOrderOfFallback(backend)

    if backends[0] == "kigumi":
      import CombineModels
      # The output model may be the first input, so keep its polydata to undo a failed attempt
      originalOutputPolyData = outputModel.GetPolyData()
      try:
        CombineModels.CombineModelsLogic().processSteps(inputModels, operations, outputModel)
        return
      except Exception as e:
        logging.exception(
          "kigumi multi-step boolean operation failed, running the steps one by one: " + str(e))
        outputModel.SetAndObservePolyData(originalOutputPolyData)

    for stepIndex, operation in enumerate(operations):
      combineModelsRobustLogic.makeBooleanOperation(
        inputModels[0] if stepIndex == 0 else outputModel,
        inputModels[stepIndex+1],
        outputModel,
        operation,
        backend = backends[0]
      )

  # Helpers

  def getBackendsInOrderOfFallback(backend):
    """
    Return the installed backends in the order they are tried: backend first,
    then the others in order of priority.
    :param backend: kigumi, CGAL or vtkbool (empty to follow the order of priority)
    """
    backends = combineModelsRobustLogic.getInstalledBackends()
    if not backends:
      raise RuntimeError("No boolean operation backend is installed. Please install the Sandbox extension")
    if backend in backends:
      backends.remove(backend)
      backends.insert(0, backend)
    elif backend:
      # An empty backend (plans saved before it could be selected) keeps the order of priority
      logging.warning(
        f"Boolean operation backend {backend} is not installed, using {backends[0]} instead")
    return backends

def installVESPA():
  """
  Install the VESPA extension, which provides the CGAL boolean operations backend,
  and offer to restart Slicer. Ask for confirmation before calling it.
  """
  extensionsManagerModel = (
    slicer.app.extensionsManagerModel() if hasattr(slicer.app, 'extensionsManagerModel') else None)
  if extensionsManagerModel is None or not hasattr(extensionsManagerModel, 'installExtensionFromServer'):
    slicer.util.infoDisplay("Please install the VESPA extension from the Extensions Manager and restart Slicer")
    return
  # The installation was already confirmed, so the Extensions Manager should not ask again
  wasInteractive = extensionsManagerModel.interactive
  extensionsManagerModel.interactive = False
  try:
    installed = extensionsManagerModel.installExtensionFromServer("VESPA", False)  # restart=False
  finally:
    extensionsManagerModel.interactive = wasInteractive
  if not installed:
    slicer.util.errorDisplay(
      "Failed to install the VESPA extension. Please install it from the Extensions Manager and restart Slicer")
    return
  if slicer.util.confirmYesNoDisplay(
    "The VESPA extension was installed. Slicer must be restarted to use the CGAL backend.\n\n"
    "Do you want to restart Slicer now?",
    windowTitle="Restart Slicer"):
    slicer.util.restart()

PREVIEW_RELEASE_OCTOBER_6TH_2024 = 33047

def saveExecutedMethodWithTelemetry(method):
    def decorated_method(self, *args, **kwargs):
        result = method(self, *args, **kwargs)
        if int(slicer.app.revision) >= PREVIEW_RELEASE_OCTOBER_6TH_2024:
          slicer.app.logUsageEvent("BoneReconstructionPlanner", method.__name__)
        #print("Saved method name: " + method.__name__)
        brpTelemetryReminderLogic.updateFunctionsWeightedCounterAndRemindAboutTelemetryIfNeeded(method.__name__)
        return result

    return decorated_method

class brpTelemetryReminderLogic:
  """
  Reminds the users that have not allowed anonymous usage statistics for BoneReconstructionPlanner to allow them.
  Each call of a weighted BRP function adds its weight to the brpFunctionsWeightedCounter setting,
  and the reminder is shown each time the counter reaches a multiple of EVENTS_PERIOD.
  """

  EVENTS_PERIOD = 80
  WEIGHT_OF_FUNCTION_NAME_DICT = {
    "onGenerateFibulaPlanesTimerTimeout": 1,
    "makeBooleanOperationsToFibulaSurgicalGuideBase": 10,
    "makeBooleanOperationsToMandibleSurgicalGuideBase": 10,
    "create3DModelOfTheReconstruction": 10,
    "exportLatestSurgicalGuidesAndNeomandibleAsSTLFilesToFolder": 15,
    "savePlanToFile": 7,
  }
  FUNCTIONS_WEIGHTED_COUNTER_SETTING_NAME = "brpFunctionsWeightedCounter"
  EXTENSION_NAME = "BoneReconstructionPlanner"
  # only one reminder waits to be shown at a time
  isTelemetryReminderDialogScheduled = False

  def getFunctionsWeightedCounter():
    """
    Return the counter saved on the settings as a stringified integer, 0 if it is missing or invalid
    """
    counterText = rs(brpTelemetryReminderLogic.FUNCTIONS_WEIGHTED_COUNTER_SETTING_NAME)
    try:
      return int(counterText)
    except (TypeError, ValueError):
      return 0

  def increaseFunctionsWeightedCounterWithWeightOfFunction(functionName):
    """
    Add the weight of the function to the counter and return True if the counter reached or went past a multiple of EVENTS_PERIOD.
    The weights make the counter jump, so checking 'counter % EVENTS_PERIOD == 0' would miss most multiples.
    """
    weight = brpTelemetryReminderLogic.WEIGHT_OF_FUNCTION_NAME_DICT.get(functionName, 0)
    if weight == 0:
      return False
    previousCounter = brpTelemetryReminderLogic.getFunctionsWeightedCounter()
    counter = previousCounter + weight
    ws(brpTelemetryReminderLogic.FUNCTIONS_WEIGHTED_COUNTER_SETTING_NAME, counter)
    eventsPeriod = brpTelemetryReminderLogic.EVENTS_PERIOD
    return (counter // eventsPeriod) > (previousCounter // eventsPeriod)

  def isTelemetryAvailable():
    """
    True if the Telemetry extension is installed and this Slicer can log usage events
    """
    return (
      hasattr(slicer.modules, "telemetry")
      and slicer.app.isUsageLoggingSupported
      and int(slicer.app.revision) >= PREVIEW_RELEASE_OCTOBER_6TH_2024
    )

  def getListFromSettingsValue(settingsValue):
    """
    QSettings lists saved on the INI file come back as None when they are empty and as a string when they have one item
    """
    if settingsValue is None:
      return []
    if isinstance(settingsValue, str):
      return [settingsValue] if settingsValue != "" else []
    return list(settingsValue)

  def isAnonymousUsageStatisticsAllowedForBRP():
    """
    True if the Telemetry extension logs the BRP usage events and it is not set to never send them
    """
    import Telemetry
    # WORKAROUND
    # shouldLogUsageEvent may return the "true" or "false" string read from the settings, and "false" is truthy
    shouldLogUsageEventResult = Telemetry.TelemetryLogic.shouldLogUsageEvent(brpTelemetryReminderLogic.EXTENSION_NAME)
    areUsageEventsLogged = str(shouldLogUsageEventResult).lower() == "true"
    areUsageEventsSent = qt.QSettings().value("TelemetrySendPolicy", "ask") != "never"
    # older Telemetry versions log the enabled extensions even with "No data collection"
    isDataCollectionOn = qt.QSettings().value("TelemetryUserResponse") != "no"
    return areUsageEventsLogged and areUsageEventsSent and isDataCollectionOn

  def allowAnonymousUsageStatisticsForBRP():
    """
    Make the Telemetry extension log the BRP usage events and, if it was set to never send them, ask before sending them.
    If Telemetry was set to "No data collection", it is set to "Disable by default" with only BRP enabled,
    the other extensions that were enabled are disabled so that none of them starts logging.
    Only the settings that change are written (Telemetry reads them with qt.QSettings).
    """
    settings = qt.QSettings()
    extensionName = brpTelemetryReminderLogic.EXTENSION_NAME
    enabledExtensionsList = brpTelemetryReminderLogic.getListFromSettingsValue(settings.value("enabledExtensions"))
    if settings.value("TelemetryUserResponse") == "no":
      otherEnabledExtensionsList = [name for name in enabledExtensionsList if name != extensionName]
      if len(otherEnabledExtensionsList) > 0:
        disabledExtensionsList = brpTelemetryReminderLogic.getListFromSettingsValue(settings.value("disabledExtensions"))
        settings.setValue(
          "disabledExtensions",
          disabledExtensionsList + [name for name in otherEnabledExtensionsList if name not in disabledExtensionsList]
        )
        enabledExtensionsList = [name for name in enabledExtensionsList if name == extensionName]
        settings.setValue("enabledExtensions", enabledExtensionsList)
      settings.setValue("TelemetryDefaultPermission", False)
      settings.setValue("TelemetryUserResponse", "yes")
    if extensionName not in enabledExtensionsList:
      enabledExtensionsList.append(extensionName)
      settings.setValue("enabledExtensions", enabledExtensionsList)
    # Telemetry's permission dialog keeps each extension in one list only
    for settingName in ["disabledExtensions", "defaultExtensions"]:
      extensionsList = brpTelemetryReminderLogic.getListFromSettingsValue(settings.value(settingName))
      if extensionName in extensionsList:
        settings.setValue(settingName, [name for name in extensionsList if name != extensionName])
    if settings.value("TelemetrySendPolicy", "ask") == "never":
      settings.setValue("TelemetrySendPolicy", "ask")

  def createTelemetryReminderMessageBox():
    """
    Return the reminder message box and its Allow button, the caller shows it with exec()
    """
    messageBox = qt.QMessageBox(slicer.util.mainWindow())
    messageBox.setWindowTitle("Help Bone Reconstruction Planner")
    messageBox.setIcon(qt.QMessageBox.Question)
    messageText = (
      "Support BoneReconstructionPlanner, allow anonymous usage statistics? No PHI is collected.\n\n"
      "You can change this later in the Telemetry module."
    )
    messageBox.setText(messageText)
    allowButton = messageBox.addButton("Allow", qt.QMessageBox.AcceptRole)
    messageBox.addButton("Not now", qt.QMessageBox.RejectRole)
    messageBox.setDefaultButton(allowButton)
    return messageBox, allowButton

  def showTelemetryReminderDialogWhenUserIsNotInteracting():
    """
    Show the reminder when no mouse button is pressed (e.g. while dragging a mandible plane) and no other dialog is open,
    otherwise try again a second later
    """
    try:
      isMouseButtonPressed = int(qt.QApplication.mouseButtons()) != int(qt.Qt.NoButton)
      if isMouseButtonPressed or (slicer.app.activeModalWidget() is not None):
        qt.QTimer.singleShot(1000, brpTelemetryReminderLogic.showTelemetryReminderDialogWhenUserIsNotInteracting)
        return
      brpTelemetryReminderLogic.isTelemetryReminderDialogScheduled = False
      # they may have been allowed on the Telemetry module meanwhile
      if brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP():
        return
      messageBox, allowButton = brpTelemetryReminderLogic.createTelemetryReminderMessageBox()
      messageBox.exec()
      if messageBox.clickedButton() == allowButton:
        brpTelemetryReminderLogic.allowAnonymousUsageStatisticsForBRP()
      messageBox.deleteLater()
    except Exception:
      brpTelemetryReminderLogic.isTelemetryReminderDialogScheduled = False
      logging.warning("Failed to show the reminder to allow anonymous usage statistics", exc_info=True)

  def updateFunctionsWeightedCounterAndRemindAboutTelemetryIfNeeded(functionName):
    """
    Called after each BRP function decorated with saveExecutedMethodWithTelemetry.
    The reminder is shown after the current operation (and the decorated functions it calls) finishes.
    Errors are only logged, the reminder must never break the planning.
    """
    try:
      eventsPeriodWasReached = brpTelemetryReminderLogic.increaseFunctionsWeightedCounterWithWeightOfFunction(functionName)
      if not eventsPeriodWasReached:
        return
      if brpTelemetryReminderLogic.isTelemetryReminderDialogScheduled:
        return
      # tests can't answer dialogs, and without the main window there is nothing to show the reminder on
      if slicer.app.testingEnabled() or (slicer.util.mainWindow() is None):
        return
      if not brpTelemetryReminderLogic.isTelemetryAvailable():
        return
      if brpTelemetryReminderLogic.isAnonymousUsageStatisticsAllowedForBRP():
        return
      brpTelemetryReminderLogic.isTelemetryReminderDialogScheduled = True
      qt.QTimer.singleShot(0, brpTelemetryReminderLogic.showTelemetryReminderDialogWhenUserIsNotInteracting)
    except Exception:
      logging.warning("Failed to update the counter of the reminder to allow anonymous usage statistics", exc_info=True)

# read setting
def rs(parameter):
  read_value = slicer.app.settings().value(f"BoneReconstructionPlanner/{parameter}")
  return read_value

# write setting
def ws(parameter, parameterValue):
  slicer.app.settings().setValue(f"BoneReconstructionPlanner/{parameter}", str(parameterValue))

# read parameter from the parameterNode
def rp(parameterNode, parameter):
  read_value = parameterNode.GetParameter(parameter)
  return read_value

# write parameter to the parameterNode
def wp(parameterNode, parameter, parameterValue):
  parameterNode.SetParameter(parameter, str(parameterValue))

def createListFromFolderID(folderID):
  shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
  createdList = []

  if folderID != shNode.GetInvalidItemID():
    myList = vtk.vtkIdList()
    shNode.GetItemChildren(folderID,myList)
    for i in range(myList.GetNumberOfIds()):
      createdList.append(shNode.GetItemDataNode(myList.GetId(i)))
  
  return createdList

def createListFromFolderName(folderName):
  shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
  folderID = shNode.GetItemByName(folderName)
  return createListFromFolderID(folderID)

def setFolderItemVisibility(folderItemID, visibility):
  pluginHandler = slicer.qSlicerSubjectHierarchyPluginHandler().instance()
  folderPlugin = pluginHandler.pluginByName("Folder")
  folderPlugin.setDisplayVisibility(folderItemID, visibility)

def setFolderItemExpanded(folderItemID, expanded):
  shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)
  shNode.SetItemExpanded(folderItemID, expanded)

# one use is to put some nodes inside a particular folder
def moveNodeToFolder(dataNode, folderID):
  shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
  dataNodeItemID = shNode.GetItemByDataNode(dataNode)
  shNode.SetItemParent(dataNodeItemID, folderID)

def removeFolder(folderID):
  # TODO: use this function where needed on the code
  shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)
  if folderID:
      shNode.RemoveItem(folderID)

def renameFolder(folderID, newName):
  shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
  if folderID:
    shNode.SetItemName(folderID, newName)

def renameFolderByName(oldFolderName, newFolderName):
  """If a folder named oldFolderName exists in the scene, rename it to newFolderName.
  Used for backward compatibility with scenes created by older module versions."""
  shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)
  folderID = shNode.GetItemByName(oldFolderName)
  if folderID and shNode.GetItemOwnerPluginName(folderID) == "Folder":
    shNode.SetItemName(folderID, newFolderName)

parentChildrenDict = {
  "": [
    "BoneReconstructionPlanner"
  ],
  "BoneReconstructionPlanner": [
    "Mandible reconstruction", 
    "Inverse mandible reconstruction", 
    "Dental Implants planning", 
    "Mandibular planes",
    "Mandibular planes 2",
    "Intersections For Centroid Calculation",
    "Fibula Segments Lengths center2center",
    "Fibula Segments Lengths proximal2proximal",
    "Fibula Segments Lengths distal2distal",
    "Intersections For Lines Calculation",
    "Fibula planes",
    "Segmentation Models",
  ],
  "Mandible reconstruction": [
    "Mandible Planes Transforms",
    "Mandible2Fibula transforms",
    "Intersections",
    "Bone Plane Cuts",
    "Cut Bones",
    "Bone Pieces Transforms",
    "Transformed Fibula Pieces",
    "Vessels Plane Cuts",
    "Cut Vessels",
    "Transformed Vessels Pieces",
    "Vessels Pieces Transforms",
    "Duplicate Fibula Bone Pieces",
    "Duplicate Fibula Bone Pieces Transforms",
    "biggerMiterBoxes Models",
    "rectanglet Models",
    "lowResolutionBiggerMiterBoxes Models",
    "miterBoxes Models",
    "previewMiterBoxes Models",
    "miterBoxes Transforms",
    "Intersections",
    "Points Intersections",
    "Fibula Cylinders Models",
    "Cylinders Transforms",
    "Mandible Cylinders Models",
    "biggerSawBoxes Models",
    "sawBoxes Models",
    "previewSawBoxes Models",
    "sawBoxes Planes",
    "sawBoxes Transforms",
    "Points Intersections",
    "Scaled Fibula Pieces",
    "fibulaTextLabels Models",
    "sawBoxTextLabels Models",
  ],
  "Inverse mandible reconstruction": [
    "Inverse Plane Cuts",
    "Inverse Append",
    "Cut Mandible Pieces",
    "Full Mandibles",
    "Transformed Mandible Pieces",
    "Transformed Full Mandible",
  ],
  "Dental Implants planning": [
    "Dental Implants Cylinders Fiducials",
    "Dental Implants Cylinders Models",
    "dentalImplants Planes",
    "Dental Implants Cylinders Transforms",
    "Fibula Dental Implants Cylinders Models",
    "Bigger Fibula Dental Implants Cylinders Models",
    "No Caps Transformed Fibula Pieces",
  ]
}

# improve the folders logic
def getFolder(requestedFolderName, unused = None, reset = False):
  currentFolderName = requestedFolderName
  parentFolderslist = []
  reachedSceneLevel = False
  while not reachedSceneLevel:
    foundParent = False
    for parentFolderName, childFolderNames in parentChildrenDict.items():
      if currentFolderName in childFolderNames:
        foundParent = True
        parentFolderslist.append(parentFolderName)
        currentFolderName = parentFolderName
        if currentFolderName == "":
          reachedSceneLevel = True
        break
    if not foundParent:
      raise ValueError(
        "getFolder: folder name '{0}' is not registered in parentChildrenDict; "
        "its parent hierarchy cannot be resolved.".format(currentFolderName)
      )

  #print(parentFolderslist)
  #return
  
  shNode = slicer.vtkMRMLSubjectHierarchyNode.GetSubjectHierarchyNode(slicer.mrmlScene)
  topLevelID = shNode.GetSceneItemID()
  requestedFolderID = shNode.GetItemByName(requestedFolderName)
  # TODO: check that there is no a dataNode with that name. E.g. use: shNode.GetItemOwnerPluginName() == "Folder"
  if reset and requestedFolderID:
    shNode.RemoveItem(requestedFolderID)
    requestedFolderID = 0
  if not requestedFolderID:
    childToParentFoldersList = [requestedFolderName] + parentFolderslist
    # create the folder hierarchy
    for i in range(len(childToParentFoldersList)-1):
      folderName = childToParentFoldersList[i]
      folderID = shNode.GetItemByName(folderName)
      if not folderID:
        folderID = shNode.CreateFolderItem(topLevelID,folderName)
      if i == 0:
        requestedFolderID = folderID
      parentFolderName = childToParentFoldersList[i+1]
      # last level, that corresponds to the scene, does not need to be created
      if parentFolderName == "":
        continue
      parentFolderID = shNode.GetItemByName(parentFolderName)
      if not parentFolderID:
        parentFolderID = shNode.CreateFolderItem(topLevelID,parentFolderName)
      shNode.SetItemParent(folderID, parentFolderID)
  return requestedFolderID

def getItem(dataNode):
  shNode = slicer.mrmlScene.GetSubjectHierarchyNode()
  nodeItemID = shNode.GetItemByDataNode(dataNode)
  return nodeItemID

# decorator to render the views once with the result of a method, instead of at almost every scene change it makes.
# Do not use it on methods that show dialogs, the views would not be updated until the dialogs are closed
def renderOnlyTheResultOfMethod(method):
  @functools.wraps(method)
  def wrapper(*args, **kwargs):
    # the rendering is resumed even if the method raises an exception
    with slicer.util.RenderBlocker():
      return method(*args, **kwargs)
  return wrapper

# decorator to update the GUI before and after running a method
def updateGUI(method):
  def wrapper(*args, **kwargs):
    slicer.app.processEvents()
    method(*args, **kwargs)
    slicer.app.processEvents()
  return wrapper

def areSegmentationsEqual(seg1, seg2):
    """Compare two segmentation nodes for equality"""
    
    # Check if both exist
    if seg1 is None or seg2 is None:
        return seg1 == seg2
    
    # Compare number of segments
    segmentation1 = seg1.GetSegmentation()
    segmentation2 = seg2.GetSegmentation()
    
    if segmentation1.GetNumberOfSegments() != segmentation2.GetNumberOfSegments():
        return False
    
    # Compare each segment
    for i in range(segmentation1.GetNumberOfSegments()):
        segmentID1 = segmentation1.GetNthSegmentID(i)
        segmentID2 = segmentation2.GetNthSegmentID(i)
        
        segment1 = segmentation1.GetSegment(segmentID1)
        segment2 = segmentation2.GetSegment(segmentID2)
        
        # Compare segment names
        if segment1.GetName() != segment2.GetName():
            return False
        
        # Compare segment representations (e.g., binary labelmap)
        if not compareSegmentRepresentationsV2(segment1, segment2):
            return False
    
    return True

def compareSegmentRepresentations(segment1, segment2):
    """Compare the actual segment data"""
    import numpy as np
    
    # Get binary labelmap representation
    rep1 = segment1.GetRepresentation(
        slicer.vtkSegmentationConverter.GetBinaryLabelmapRepresentationName()
    )
    rep2 = segment2.GetRepresentation(
        slicer.vtkSegmentationConverter.GetBinaryLabelmapRepresentationName()
    )
    
    if rep1 is None or rep2 is None:
        return rep1 == rep2
    
    # Convert to numpy arrays and compare
    array1 = slicer.util.arrayFromVolume(rep1)
    array2 = slicer.util.arrayFromVolume(rep2)
    
    return np.array_equal(array1, array2)

def compareSegmentRepresentationsV2(segment1, segment2):
    """Compare the actual segment data"""
    import numpy as np
    
    # Get binary labelmap representation
    rep1 = segment1.GetRepresentation(
        slicer.vtkSegmentationConverter.GetBinaryLabelmapRepresentationName()
    )
    rep2 = segment2.GetRepresentation(
        slicer.vtkSegmentationConverter.GetBinaryLabelmapRepresentationName()
    )
    
    if rep1 is None or rep2 is None:
        return rep1 == rep2
    
    # Convert vtkOrientedImageData to numpy arrays
    from vtk.util import numpy_support
    array1 = numpy_support.vtk_to_numpy(rep1.GetPointData().GetScalars())
    array2 = numpy_support.vtk_to_numpy(rep2.GetPointData().GetScalars())
    
    # Reshape arrays to match image dimensions
    dims1 = rep1.GetDimensions()
    dims2 = rep2.GetDimensions()
    
    # Check if dimensions match
    if dims1 != dims2:
        return False
    
    array1 = array1.reshape(dims1[::-1])  # VTK uses (x,y,z), numpy uses (z,y,x)
    array2 = array2.reshape(dims2[::-1])
    
    return np.array_equal(array1, array2)

def areVolumesEqual(vol1, vol2):
    """Compare two volume nodes for equality"""
    
    # Check if both exist
    if vol1 is None or vol2 is None:
        return vol1 == vol2
    
    # Compare image data dimensions
    imgData1 = vol1.GetImageData()
    imgData2 = vol2.GetImageData()
    
    if imgData1.GetDimensions() != imgData2.GetDimensions():
        return False
    
    # Compare voxel data
    array1 = slicer.util.arrayFromVolume(vol1)
    array2 = slicer.util.arrayFromVolume(vol2)
    
    return np.array_equal(array1, array2)

def getVolumeAreaAndBoundsOfModel(modelNode):
  """Volume, surface area and bounds of the model polydata (without applying its transform)"""
  triangleFilter = vtk.vtkTriangleFilter()
  triangleFilter.SetInputData(modelNode.GetPolyData())
  triangleFilter.SetPassLines(0)
  triangleFilter.Update()

  massProperties = vtk.vtkMassProperties()
  massProperties.SetInputData(triangleFilter.GetOutput())
  massProperties.Update()
  return massProperties.GetVolume(), massProperties.GetSurfaceArea(), list(modelNode.GetPolyData().GetBounds())

def getTopologyOfModel(modelNode):
  """Number of boundary and non-manifold edges, number of connected regions and Euler characteristic
  (points - edges + faces: 2 for a closed surface without holes, 0 for a closed surface with one through hole)
  of the model polydata. Coincident points are merged first, e.g. vtkCubeSource duplicates the corners of the box.
  """
  cleanFilter = vtk.vtkCleanPolyData()
  cleanFilter.SetInputData(modelNode.GetPolyData())
  cleanFilter.Update()
  cleanPolyData = cleanFilter.GetOutput()

  boundaryEdgesFilter = vtk.vtkFeatureEdges()
  boundaryEdgesFilter.SetInputData(cleanPolyData)
  boundaryEdgesFilter.BoundaryEdgesOn()
  boundaryEdgesFilter.NonManifoldEdgesOff()
  boundaryEdgesFilter.FeatureEdgesOff()
  boundaryEdgesFilter.ManifoldEdgesOff()
  boundaryEdgesFilter.Update()

  nonManifoldEdgesFilter = vtk.vtkFeatureEdges()
  nonManifoldEdgesFilter.SetInputData(cleanPolyData)
  nonManifoldEdgesFilter.BoundaryEdgesOff()
  nonManifoldEdgesFilter.NonManifoldEdgesOn()
  nonManifoldEdgesFilter.FeatureEdgesOff()
  nonManifoldEdgesFilter.ManifoldEdgesOff()
  nonManifoldEdgesFilter.Update()

  connectivityFilter = vtk.vtkPolyDataConnectivityFilter()
  connectivityFilter.SetInputData(cleanPolyData)
  connectivityFilter.SetExtractionModeToAllRegions()
  connectivityFilter.Update()

  extractEdgesFilter = vtk.vtkExtractEdges()
  extractEdgesFilter.SetInputData(cleanPolyData)
  extractEdgesFilter.Update()

  return {
    "numberOfBoundaryEdges": boundaryEdgesFilter.GetOutput().GetNumberOfCells(),
    "numberOfNonManifoldEdges": nonManifoldEdgesFilter.GetOutput().GetNumberOfCells(),
    "numberOfRegions": connectivityFilter.GetNumberOfExtractedRegions(),
    "eulerCharacteristic": (
      cleanPolyData.GetNumberOfPoints()
      - extractEdgesFilter.GetOutput().GetNumberOfCells()
      + cleanPolyData.GetNumberOfPolys()
    ),
  }

def getGeometricDifferencesBetweenModels(modelNode1, modelNode2):
  """Compare the polydata of two models (without applying their transforms),
  e.g. a model created by BoneReconstructionPlanner and the same model saved as .stl.
  The number of points is not compared because file formats like .stl merge points.
  """
  volume1, area1, bounds1 = getVolumeAreaAndBoundsOfModel(modelNode1)
  volume2, area2, bounds2 = getVolumeAreaAndBoundsOfModel(modelNode2)

  hausdorffDistanceFilter = vtk.vtkHausdorffDistancePointSetFilter()
  hausdorffDistanceFilter.SetInputData(0, modelNode1.GetPolyData())
  hausdorffDistanceFilter.SetInputData(1, modelNode2.GetPolyData())
  hausdorffDistanceFilter.SetTargetDistanceMethodToPointToCell()
  hausdorffDistanceFilter.Update()

  return {
    "relativeVolumeDifference": abs(volume1 - volume2)/abs(volume2),
    "relativeAreaDifference": abs(area1 - area2)/abs(area2),
    "maximumBoundsDifference_mm": float(np.max(np.abs(np.array(bounds1) - np.array(bounds2)))),
    "hausdorffDistance_mm": hausdorffDistanceFilter.GetHausdorffDistance(),
  }

def ensureExplicitCellArraysStorage(polyData):
  # VTK >= 9.6 may store cell arrays with implicit ("fixed-size") offsets, and
  # vtkClipClosedSurface never finishes on such inputs (spins forever in
  # vtkContourTriangulator); force explicit offsets before clipping.
  # No-op on older VTK and on already-explicit arrays.
  for cells in (polyData.GetVerts(), polyData.GetLines(),
                polyData.GetPolys(), polyData.GetStrips()):
    if (
      cells is not None
      and hasattr(cells, "IsStorageFixedSize")
      and cells.IsStorageFixedSize()
    ):
      cells.ConvertToDefaultStorage()

def getSegmentIDWithName(segmentName, segmentationNode):
    """Get a segment by name from a segmentation node"""
    if segmentationNode is None:
        return None
    
    segmentation = segmentationNode.GetSegmentation()
    
    for i in range(segmentation.GetNumberOfSegments()):
        segmentID = segmentation.GetNthSegmentID(i)
        segment = segmentation.GetSegment(segmentID)
        
        if segment.GetName() == segmentName:
            return segmentID    
    
    return None

# A single isolated segment editor widget, created on first use and kept alive
# for the rest of the Slicer session. createHollowWithMargin needs its own
# editor (so it never disturbs the module's shared GUI editor or its node), but
# it must NOT create-and-destroy one per call: destroying a
# qMRMLSegmentEditorWidget garbage-collects every effect it instantiated,
# including the AutoComplete effects (Grow from seeds / Fill between slices).
# Their __del__ calls observeSegmentation(False), which unconditionally calls
# scriptedEffect.parameterSetNode() before any guard, and by then the backing
# C++ qSlicerSegmentEditorScriptedEffect is already destroyed, raising
# "Exception ignored in __del__ ... destroyed qSlicerSegmentEditorScriptedEffect".
# Reusing one persistent widget means those effects are not destroyed while Slicer
# is in use, so the faulty __del__ does not run.
# See https://github.com/Slicer/Slicer/issues/7392
# The widget has to be released when Slicer quits, because its
# vtkSlicerSegmentEditorLogic holds a reference to the scene: otherwise the scene
# leaks and Slicer exits with an error if VTK was built with vtkDebugLeaks
_reusableSegmentEditorWidget = None

def _getReusableSegmentEditorWidget():
  global _reusableSegmentEditorWidget
  if _reusableSegmentEditorWidget is None:
    widget = slicer.qMRMLSegmentEditorWidget()
    widget.setMRMLScene(slicer.mrmlScene)
    _reusableSegmentEditorWidget = widget
    slicer.app.connect("aboutToQuit()", releaseReusableSegmentEditorWidget)
  return _reusableSegmentEditorWidget

def releaseReusableSegmentEditorWidget():
  global _reusableSegmentEditorWidget
  _reusableSegmentEditorWidget = None

def rasterizeClosedSurfaceOnIsotropicGrid(surfacePolyData, origin, spacing, dims):
  # axis-aligned (identity-direction) fine geometry in RAS, as an
  # image-to-world matrix (spacing on the diagonal, grid origin in translation)
  imageToWorld = vtk.vtkMatrix4x4()
  imageToWorld.SetElement(0, 0, spacing)
  imageToWorld.SetElement(1, 1, spacing)
  imageToWorld.SetElement(2, 2, spacing)
  imageToWorld.SetElement(0, 3, origin[0])
  imageToWorld.SetElement(1, 3, origin[1])
  imageToWorld.SetElement(2, 3, origin[2])

  # the grid has identity directions (axis-aligned in RAS), so the
  # surface can be voxelized with a plain image stencil in RAS coordinates.
  whiteImage = vtk.vtkImageData()
  whiteImage.SetExtent(0, dims[0] - 1, 0, dims[1] - 1, 0, dims[2] - 1)
  whiteImage.SetSpacing(spacing, spacing, spacing)
  whiteImage.SetOrigin(*origin)
  whiteImage.AllocateScalars(vtk.VTK_UNSIGNED_CHAR, 1)
  whiteImage.GetPointData().GetScalars().Fill(1)

  pol2stenc = vtk.vtkPolyDataToImageStencil()
  pol2stenc.SetInputData(surfacePolyData)
  pol2stenc.SetOutputOrigin(origin)
  pol2stenc.SetOutputSpacing(spacing, spacing, spacing)
  pol2stenc.SetOutputWholeExtent(whiteImage.GetExtent())
  pol2stenc.Update()

  imgstenc = vtk.vtkImageStencil()
  imgstenc.SetInputData(whiteImage)
  imgstenc.SetStencilConnection(pol2stenc.GetOutputPort())
  imgstenc.ReverseStencilOff()
  imgstenc.SetBackgroundValue(0)
  imgstenc.Update()

  labelmap = slicer.vtkOrientedImageData()
  labelmap.DeepCopy(imgstenc.GetOutput())
  labelmap.SetGeometryFromImageToWorldMatrix(imageToWorld)
  return labelmap

def clipClosedSurfaceWithBoxBounds(surfacePolyData, boxBounds):
  # Clips a closed surface to an axis-aligned box and caps it, so it stays closed.
  # Returns the input unchanged if the box does not cut it
  boxPlanes = vtk.vtkPlaneCollection()
  for i in range(3):
    lowerPlaneNormal = [0.0, 0.0, 0.0]
    lowerPlaneNormal[i] = 1.0
    lowerPlaneOrigin = [0.0, 0.0, 0.0]
    lowerPlaneOrigin[i] = boxBounds[2 * i]
    lowerPlane = vtk.vtkPlane()
    lowerPlane.SetNormal(lowerPlaneNormal)
    lowerPlane.SetOrigin(lowerPlaneOrigin)
    boxPlanes.AddItem(lowerPlane)

    upperPlaneNormal = [0.0, 0.0, 0.0]
    upperPlaneNormal[i] = -1.0
    upperPlaneOrigin = [0.0, 0.0, 0.0]
    upperPlaneOrigin[i] = boxBounds[2 * i + 1]
    upperPlane = vtk.vtkPlane()
    upperPlane.SetNormal(upperPlaneNormal)
    upperPlane.SetOrigin(upperPlaneOrigin)
    boxPlanes.AddItem(upperPlane)

  ensureExplicitCellArraysStorage(surfacePolyData) # WORKAROUND
  clipper = vtk.vtkClipClosedSurface()
  clipper.SetInputData(surfacePolyData)
  clipper.SetClippingPlanes(boxPlanes)
  clipper.InsideOutOff()
  clipper.Update()
  if clipper.GetOutput().GetNumberOfPoints() > 0:
    return clipper.GetOutput()
  return surfacePolyData

def computeDistanceMapToMaskVoxels(maskArray, spacing):
  # Distance in mm from every voxel to the nearest voxel of the mask (0 on the mask)
  import SimpleITK as sitk
  maskImage = sitk.GetImageFromArray(maskArray.astype(np.uint8))
  maskImage.SetSpacing([spacing] * 3)
  distanceImage = sitk.SignedMaurerDistanceMap(
    maskImage, insideIsPositive=False, squaredDistance=False, useImageSpacing=True)
  return sitk.GetArrayFromImage(distanceImage)

def getAreaWeightedAverageNormalOfSurface(surfacePolyData):
  # Sum of the triangle normals weighted by their areas, normalized. None if they cancel out
  from vtk.util import numpy_support
  triangleFilter = vtk.vtkTriangleFilter()
  triangleFilter.SetInputData(surfacePolyData)
  triangleFilter.PassVertsOff()
  triangleFilter.PassLinesOff()
  triangleFilter.Update()
  trianglesPolyData = triangleFilter.GetOutput()
  if trianglesPolyData.GetNumberOfCells() == 0:
    return None
  pointsArray = numpy_support.vtk_to_numpy(trianglesPolyData.GetPoints().GetData())
  trianglePointIds = numpy_support.vtk_to_numpy(
    trianglesPolyData.GetPolys().GetConnectivityArray()).reshape(-1, 3)
  firstPoints = pointsArray[trianglePointIds[:, 0]]
  # each cross product is twice the triangle area long
  areaWeightedNormalsSum = np.cross(
    pointsArray[trianglePointIds[:, 1]] - firstPoints,
    pointsArray[trianglePointIds[:, 2]] - firstPoints).sum(axis=0)
  areaWeightedNormalsSumLength = np.linalg.norm(areaWeightedNormalsSum)
  if areaWeightedNormalsSumLength == 0:
    return None
  return areaWeightedNormalsSum / areaWeightedNormalsSumLength

def getPointsInsideClosedCurveAlongDirection(pointsArray, closedCurvePointsArray, direction):
  # Whether each point is inside the prism made by moving the closed curve along the direction
  # both ways: the points and the curve are projected on the plane perpendicular to the direction
  # and tested with the even-odd rule
  direction = np.array(direction, dtype=float) / np.linalg.norm(direction)
  firstAxis = np.cross(direction, [1.0, 0.0, 0.0])
  if np.linalg.norm(firstAxis) < 0.1:
    firstAxis = np.cross(direction, [0.0, 1.0, 0.0])
  firstAxis = firstAxis / np.linalg.norm(firstAxis)
  secondAxis = np.cross(direction, firstAxis)
  pointsU = pointsArray @ firstAxis
  pointsV = pointsArray @ secondAxis
  curveU = closedCurvePointsArray @ firstAxis
  curveV = closedCurvePointsArray @ secondAxis

  # with the points sorted by V, each segment only visits the points of the rows it spans
  pointsOrder = np.argsort(pointsV)
  sortedPointsU = pointsU[pointsOrder]
  sortedPointsV = pointsV[pointsOrder]
  sortedPointsAreInside = np.zeros(len(pointsArray), dtype=bool)
  numberOfCurvePoints = len(closedCurvePointsArray)
  for i in range(numberOfCurvePoints):
    nextI = (i + 1) % numberOfCurvePoints
    if curveV[i] == curveV[nextI]:
      continue
    # the segment spans the rows from its lower V (included) to its higher V (excluded)
    firstPointIndex = np.searchsorted(sortedPointsV, min(curveV[i], curveV[nextI]), side='left')
    lastPointIndex = np.searchsorted(sortedPointsV, max(curveV[i], curveV[nextI]), side='left')
    if firstPointIndex == lastPointIndex:
      continue
    # flip the points whose ray along +U crosses this segment
    segmentUAtPointRow = curveU[i] + (sortedPointsV[firstPointIndex:lastPointIndex] - curveV[i]) * (
      (curveU[nextI] - curveU[i]) / (curveV[nextI] - curveV[i]))
    sortedPointsAreInside[firstPointIndex:lastPointIndex] ^= (
      sortedPointsU[firstPointIndex:lastPointIndex] < segmentUAtPointRow)
  pointsAreInside = np.zeros(len(pointsArray), dtype=bool)
  pointsAreInside[pointsOrder] = sortedPointsAreInside
  return pointsAreInside

def getMaskVoxelsInsideClosedCurveAlongDirection(maskArray, origin, spacing, closedCurvePointsArray, direction):
  # The voxels of the mask whose centers are inside the prism made by moving the closed curve
  # along the direction. The mask is indexed [k, j, i] on an isotropic grid
  maskVoxelIndices = np.nonzero(maskArray)
  maskVoxelCenters = np.column_stack([
    origin[0] + maskVoxelIndices[2] * spacing,
    origin[1] + maskVoxelIndices[1] * spacing,
    origin[2] + maskVoxelIndices[0] * spacing,
  ])
  voxelsAreInsideCurve = getPointsInsideClosedCurveAlongDirection(
    maskVoxelCenters, closedCurvePointsArray, direction)
  insideCurveMaskArray = np.zeros_like(maskArray, dtype=bool)
  insideCurveMaskArray[tuple(index[voxelsAreInsideCurve] for index in maskVoxelIndices)] = True
  return insideCurveMaskArray

def createGuideBaseOnPatchWithMarginAndThickness(
    boneSurfacePolyData,
    patchPolyData,
    marginSizeMm,
    thicknessMm,
    maximumSpacingMm=None,
    enclosingCurvePointsArray=None
):
  # Builds a guide base over a patch of a closed bone surface fully in labelmap domain:
  # the voxels whose distance to the bone is between marginSizeMm and marginSizeMm + thicknessMm
  # and whose nearest bone surface voxel is on the patch. So the thickness is measured
  # perpendicular to the bone, and so are the walls at the rim, which fan out past the patch on
  # convex bone. If the closed curve that cut the patch is given (enclosingCurvePointsArray, Nx3)
  # the guide base is also trimmed to the prism of that curve along the average normal of the
  # patch: then its rim follows the curve, and only the bone inside that prism competes with
  # the patch.
  # The surface of a labelmap is closed and does not intersect itself, which an extruded
  # patch does on steep bone. Only a small box around the patch is voxelized.
  # Returns None if there is no guide base.
  import scipy.ndimage
  from vtk.util import numpy_support
  maximumNumberOfVoxels = 50_000_000   # ~50 MB uint8 budget; tune as needed

  # the Curve cut output keeps unused points of the whole bone, they must not count in the bounds
  removeUnusedPointsFilter = vtk.vtkCleanPolyData()
  removeUnusedPointsFilter.SetInputData(patchPolyData)
  removeUnusedPointsFilter.PointMergingOff()
  removeUnusedPointsFilter.Update()
  usedPatchPolyData = removeUnusedPointsFilter.GetOutput()
  if usedPatchPolyData.GetNumberOfCells() == 0:
    return None

  # the guide base is at most marginSizeMm + thicknessMm away from the patch, the extra mm keep
  # the bone that competes with the patch for the nearest voxels inside the box
  patchBounds = [0.0] * 6
  usedPatchPolyData.GetBounds(patchBounds)
  pad = marginSizeMm + thicknessMm + 2.0
  boxBounds = [
    patchBounds[0] - pad, patchBounds[1] + pad,
    patchBounds[2] - pad, patchBounds[3] + pad,
    patchBounds[4] - pad, patchBounds[5] + pad,
  ]
  # vtkPolyDataToImageStencil visits every cell of its input for every slice,
  # so the whole high resolution bone is clipped to the box first
  boneSurfaceInsideBox = clipClosedSurfaceWithBoxBounds(boneSurfacePolyData, boxBounds)

  # half the margin so it does not snap to whole voxels, at most 0.2 mm so the rim and the
  # bone contact surface stay smooth, never coarser than the source segmentation, and
  # coarsened only if the voxel budget is exceeded
  extentMm = [boxBounds[2 * i + 1] - boxBounds[2 * i] for i in range(3)]
  affordableSpacing = (
      extentMm[0] * extentMm[1] * extentMm[2] / maximumNumberOfVoxels
  ) ** (1.0 / 3.0)
  desiredSpacing = 0.2
  if marginSizeMm > 0:
    desiredSpacing = min(desiredSpacing, marginSizeMm / 2.0)
  if maximumSpacingMm is not None:
    desiredSpacing = min(desiredSpacing, maximumSpacingMm)
  spacing = max(desiredSpacing, affordableSpacing)
  if spacing > desiredSpacing:
    logging.warning(
        f"createGuideBaseOnPatchWithMarginAndThickness: the guide base cannot be voxelized at "
        f"{desiredSpacing:.3f}mm within the {maximumNumberOfVoxels} voxel budget; "
        f"using {spacing:.3f}mm spacing (the guide base will be coarse).")

  dims = [max(1, int(np.ceil(extentMm[i] / spacing))) for i in range(3)]
  origin = (boxBounds[0], boxBounds[2], boxBounds[4])
  logging.info(
      f"createGuideBaseOnPatchWithMarginAndThickness: {dims[0]}x{dims[1]}x{dims[2]} voxels "
      f"at {spacing:.3f}mm spacing")
  boneLabelmap = rasterizeClosedSurfaceOnIsotropicGrid(boneSurfaceInsideBox, origin, spacing, dims)
  # numpy arrays of the grid are indexed [k, j, i]
  boneMask = numpy_support.vtk_to_numpy(
    boneLabelmap.GetPointData().GetScalars()).reshape(dims[2], dims[1], dims[0]) > 0

  # bone voxels with a face neighbor outside the bone. The bone goes on beyond the box,
  # so the border of the grid is not a bone boundary
  boneBoundaryMask = boneMask & ~scipy.ndimage.binary_erosion(boneMask, border_value=1)

  # voxels the patch passes through, on the same grid. vtkVoxelModeller visits the cells
  # one by one and only the voxels around each of them
  voxelModeller = vtk.vtkVoxelModeller()
  voxelModeller.SetInputData(usedPatchPolyData)
  voxelModeller.SetSampleDimensions(dims)
  voxelModeller.SetModelBounds(
    origin[0], origin[0] + (dims[0] - 1) * spacing,
    origin[1], origin[1] + (dims[1] - 1) * spacing,
    origin[2], origin[2] + (dims[2] - 1) * spacing)
  voxelModeller.SetScalarTypeToUnsignedChar()
  # the maximum distance is a fraction of the largest grid dimension: one voxel
  voxelModeller.SetMaximumDistance(1.0 / max(max(dims) - 1, 1))
  voxelModeller.Update()
  patchCrossedMask = numpy_support.vtk_to_numpy(
    voxelModeller.GetOutput().GetPointData().GetScalars()).reshape(dims[2], dims[1], dims[0]) > 0
  # the patch runs between the bone boundary voxels and their outside neighbors
  patchBoundaryMask = boneBoundaryMask & scipy.ndimage.binary_dilation(patchCrossedMask)

  # the prism of the enclosing curve along the average normal of the patch
  patchAverageNormal = None
  if enclosingCurvePointsArray is not None and len(enclosingCurvePointsArray) >= 3:
    patchAverageNormal = getAreaWeightedAverageNormalOfSurface(usedPatchPolyData)
    enclosingCurvePointsArray = np.asarray(enclosingCurvePointsArray, dtype=float)
  trimWithEnclosingCurve = patchAverageNormal is not None

  # The bone surface that competes with the patch for the nearest voxels. When the prism trims
  # the guide base only the bone inside the prism competes (the far side of the bone and whatever
  # else the prism meets): the bone just outside the curve would carve the rim of the guide base
  # on concave bone, inside the curve
  competingBoneBoundaryMask = boneBoundaryMask & ~patchBoundaryMask
  if trimWithEnclosingCurve:
    competingBoneBoundaryMask = getMaskVoxelsInsideClosedCurveAlongDirection(
      competingBoneBoundaryMask, origin, spacing, enclosingCurvePointsArray, patchAverageNormal)

  # distance to the bone surface, and whether the nearest bone surface voxel is on the patch.
  # Distances are measured to the centers of the boundary voxels, like the Margin effect does
  distancesToBone = computeDistanceMapToMaskVoxels(boneBoundaryMask, spacing)
  nearestBoneIsPatch = np.ones_like(boneMask)
  if competingBoneBoundaryMask.any():
    nearestBoneIsPatch = (
      computeDistanceMapToMaskVoxels(patchBoundaryMask, spacing) <=
      computeDistanceMapToMaskVoxels(competingBoneBoundaryMask, spacing)
    )

  guideBaseMask = (
    ~boneMask &
    (distancesToBone > marginSizeMm) &
    (distancesToBone <= marginSizeMm + thicknessMm) &
    nearestBoneIsPatch
  )
  del distancesToBone, nearestBoneIsPatch
  if trimWithEnclosingCurve:
    guideBaseMask = getMaskVoxelsInsideClosedCurveAlongDirection(
      guideBaseMask, origin, spacing, enclosingCurvePointsArray, patchAverageNormal)

  # Remove the slivers thinner than about 2 voxels (they appear at the rim where other bone
  # is almost as near as the patch): they cannot be printed, and smoothing their surface
  # makes it intersect itself. Then keep the largest piece
  guideBaseMask = scipy.ndimage.binary_opening(guideBaseMask)
  componentLabels, numberOfComponents = scipy.ndimage.label(guideBaseMask)
  if numberOfComponents == 0:
    return None
  componentSizes = np.bincount(componentLabels.ravel())
  componentSizes[0] = 0
  guideBaseMask = componentLabels == np.argmax(componentSizes)

  guideBaseLabelmap = slicer.vtkOrientedImageData()
  guideBaseLabelmap.ShallowCopy(boneLabelmap)
  guideBaseLabelmap.GetPointData().SetScalars(
    numpy_support.numpy_to_vtk(guideBaseMask.ravel().astype(np.uint8), deep=True, array_type=vtk.VTK_UNSIGNED_CHAR))

  # The closed surface conversion of a segmentation that is not in the scene. Flying edges
  # and no decimation: decimation could make the surface intersect itself again
  binaryLabelmapName = slicer.vtkSegmentationConverter.GetSegmentationBinaryLabelmapRepresentationName()
  closedSurfaceName = slicer.vtkSegmentationConverter.GetSegmentationClosedSurfaceRepresentationName()
  segmentation = slicer.vtkSegmentation()
  segmentation.SetSourceRepresentationName(binaryLabelmapName)
  guideBaseSegment = slicer.vtkSegment()
  guideBaseSegment.AddRepresentation(binaryLabelmapName, guideBaseLabelmap)
  segmentation.AddSegment(guideBaseSegment, "guideBase")
  conversionRule = slicer.vtkBinaryLabelmapToClosedSurfaceConversionRule
  segmentation.SetConversionParameter(conversionRule.GetSmoothingFactorParameterName(), "0.5")
  segmentation.SetConversionParameter(conversionRule.GetDecimationFactorParameterName(), "0.0")
  segmentation.SetConversionParameter(conversionRule.GetConversionMethodParameterName(), "0")
  segmentation.CreateRepresentation(closedSurfaceName)

  guideBasePolyData = vtk.vtkPolyData()
  guideBasePolyData.DeepCopy(guideBaseSegment.GetRepresentation(closedSurfaceName))
  if guideBasePolyData.GetNumberOfPoints() == 0:
    return None
  return guideBasePolyData

def createMarginSurfaceInsideBounds(
    surfacePolyData,
    bounds,
    marginSizeMm,
    maximumSpacingMm=None
):
  # Grows a closed surface by marginSizeMm in labelmap domain, but only inside
  # a small box around bounds (plus padding). The returned closed surface is
  # only meaningful inside that box: its walls are flat caps where the box cut
  # the bone. Restricting the grid to the box is what keeps a very fine
  # spacing affordable (the whole bone extent is never allocated).
  maximumNumberOfVoxels = 50_000_000   # ~50 MB uint8 budget; tune as needed

  # the grown surface at a point only depends on the bone within marginSizeMm
  # of it, so 2*margin keeps the grown surface over bounds exact, and the extra
  # mm leave a ring around it (e.g. for a curve cut to project its loop on)
  pad = 2.0 * marginSizeMm + 3.0
  boxBounds = [
    bounds[0] - pad, bounds[1] + pad,
    bounds[2] - pad, bounds[3] + pad,
    bounds[4] - pad, bounds[5] + pad,
  ]

  # Clip the surface to the box before rasterizing it. vtkPolyDataToImageStencil
  # visits every cell of its input for every slice, so feeding it the whole
  # high resolution bone would dominate the computing time.
  surfaceInsideBox = clipClosedSurfaceWithBoxBounds(surfacePolyData, boxBounds)

  extentMm = [boxBounds[2 * i + 1] - boxBounds[2 * i] for i in range(3)]

  # same spacing rule as createHollowWithMargin: half the margin so it does
  # not snap to whole voxels, never coarser than the source segmentation, and
  # coarsened only if the voxel budget is exceeded
  affordableSpacing = (
      extentMm[0] * extentMm[1] * extentMm[2] / maximumNumberOfVoxels
  ) ** (1.0 / 3.0)
  desiredSpacing = marginSizeMm / 2.0
  if maximumSpacingMm is not None:
    desiredSpacing = min(desiredSpacing, maximumSpacingMm)
  fineSpacing = max(desiredSpacing, affordableSpacing)

  if fineSpacing > marginSizeMm:
    logging.warning(
        f"createMarginSurfaceInsideBounds: margin {marginSizeMm}mm cannot be represented "
        f"within the {maximumNumberOfVoxels} voxel budget for this geometry; "
        f"using {fineSpacing:.3f}mm spacing (margin will be coarse).")

  dims = [max(1, int(np.ceil(extentMm[i] / fineSpacing))) for i in range(3)]
  origin = (boxBounds[0], boxBounds[2], boxBounds[4])
  logging.info(
      f"createMarginSurfaceInsideBounds: {dims[0]}x{dims[1]}x{dims[2]} voxels "
      f"at {fineSpacing:.3f}mm spacing")
  boneLabelmap = rasterizeClosedSurfaceOnIsotropicGrid(surfaceInsideBox, origin, fineSpacing, dims)

  # Run the Margin effect on a temporary segmentation node whose own geometry
  # IS the fine grid (see createHollowWithMargin for why the reference image
  # geometry must be pinned and why the editor widget is a reused one)
  marginSegmentID = "marginSurface"
  tempSegmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
  # keep it visible: the Margin effect asks with a modal dialog to show a hidden segment
  tempSegmentationNode.CreateDefaultDisplayNodes()
  tempSegmentationNode.GetSegmentation().AddEmptySegment(marginSegmentID, marginSegmentID)
  slicer.vtkSlicerSegmentationsModuleLogic.SetBinaryLabelmapToSegment(
      boneLabelmap, tempSegmentationNode, marginSegmentID,
      slicer.vtkSlicerSegmentationsModuleLogic.MODE_REPLACE)
  tempSegmentationNode.GetSegmentation().SetConversionParameter(
      slicer.vtkSegmentationConverter.GetReferenceImageGeometryParameterName(),
      slicer.vtkSegmentationConverter.SerializeImageGeometry(boneLabelmap))

  segmentEditorWidget = _getReusableSegmentEditorWidget()
  segmentEditorNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentEditorNode")
  segmentEditorWidget.setMRMLSegmentEditorNode(segmentEditorNode)
  segmentEditorWidget.setSegmentationNode(tempSegmentationNode)
  segmentEditorNode.SetOverwriteMode(slicer.vtkMRMLSegmentEditorNode.OverwriteNone)
  segmentEditorNode.SetMaskMode(slicer.vtkMRMLSegmentationNode.EditAllowedEverywhere)
  segmentEditorNode.SetSourceVolumeIntensityMask(False)
  segmentEditorNode.SetSelectedSegmentID(marginSegmentID)

  segmentEditorWidget.setCurrentSegmentID(marginSegmentID)
  segmentEditorWidget.setActiveEffectByName("Margin")
  effect = segmentEditorWidget.activeEffect()
  effect.setParameter("MarginSizeMm", str(marginSizeMm)) # positive = grow
  effect.self().onApply()

  # detach the reusable editor widget from the nodes before removing them
  segmentEditorWidget.setActiveEffectByName("None")
  segmentEditorWidget.setSegmentationNode(None)
  segmentEditorWidget.setMRMLSegmentEditorNode(None)

  tempSegmentationNode.GetSegmentation().CreateRepresentation(
      slicer.vtkSegmentationConverter.GetSegmentationClosedSurfaceRepresentationName())
  marginSurface = vtk.vtkPolyData()
  slicer.vtkSlicerSegmentationsModuleLogic.GetSegmentClosedSurfaceRepresentation(
      tempSegmentationNode, marginSegmentID, marginSurface)

  slicer.mrmlScene.RemoveNode(segmentEditorNode)
  slicer.mrmlScene.RemoveNode(tempSegmentationNode)

  return marginSurface

def createHollowWithMargin(
    segmentationNode,
    fibulaSegmentName,
    marginSizeMm,
    vesselThicknessMm,
    clippingPlanes=None
):
  seg = segmentationNode
  seg.GetSegmentation().CreateRepresentation(slicer.vtkSegmentationConverter.GetSegmentationClosedSurfaceRepresentationName())
  fibulaSegmentID = getSegmentIDWithName(fibulaSegmentName, segmentationNode)
  if fibulaSegmentID is None:
    fibulaSegmentID = seg.GetSegmentation().GetNthSegmentID(0)
  
  hollowSegmentName = fibulaSegmentName + "_Hollow"
  hollowSegmentID = hollowSegmentName

  if marginSizeMm == 0.0:
    # No margin requested: keep the original behavior, which copies the fibula
    # straight onto the caller's segmentation node and hollows it in place. The
    # fine-grid machinery below only exists to resolve a sub-voxel margin, so it
    # is pointless (and slower) when there is no margin to render.
    segDisplayNode = seg.GetDisplayNode()
    segmentationVisibilityState = segDisplayNode.GetVisibility()
    segDisplayNode.SetVisibility(True)

    # set up segment editor and configure it
    segmentEditorWidget = slicer.modules.segmenteditor.widgetRepresentation().self().editor
    segmentEditorNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentEditorNode")
    segmentEditorWidget.setMRMLSegmentEditorNode(segmentEditorNode)
    segmentEditorWidget.setSegmentationNode(segmentationNode)
    #segmentEditorWidget.setSourceVolumeNode(volumeNode)

    segmentEditorNode.SetOverwriteMode(slicer.vtkMRMLSegmentEditorNode.OverwriteNone)
    segmentEditorNode.SetMaskMode(slicer.vtkMRMLSegmentationNode.EditAllowedEverywhere)
    segmentEditorNode.SetSourceVolumeIntensityMask(False)

    hollowSegmentID = getSegmentIDWithName(hollowSegmentName, segmentationNode)
    if not hollowSegmentID:
      hollowSegmentID = hollowSegmentName
      seg.GetSegmentation().AddEmptySegment(
        hollowSegmentID,
        hollowSegmentID
      )

    segmentEditorNode.SetSelectedSegmentID(hollowSegmentID)
    segmentEditorWidget.setActiveEffectByName("Logical operators")
    effect = segmentEditorWidget.activeEffect()
    effect.setParameter("Operation","COPY") # change the operation here
    effect.setParameter("ModifierSegmentID",fibulaSegmentID)
    effect.self().onApply()

    segmentEditorWidget.setCurrentSegmentID(hollowSegmentID)
    segmentEditorWidget.setActiveEffectByName("Hollow")
    effect = segmentEditorWidget.activeEffect()
    effect.setParameter("ShellThicknessMm", str(vesselThicknessMm))
    effect.self().onApply()

    segDisplayNode.SetVisibility(segmentationVisibilityState)

    return hollowSegmentID

  # --- Fill the hollow segment with the fibula, resampled onto a fine grid ---
  # The Margin/Hollow effects measure distances in mm but snap them to whole
  # voxels of the labelmap they operate on. The fibula segmentation can be
  # coarse (e.g. a few mm in slice direction), so a 0.5mm margin would round up
  # to a full voxel (~the observed ~4mm error). We therefore rebuild the hollow
  # segment's labelmap on a fine isotropic grid that the effects then edit.
  #
  # OOM is bounded two ways: the grid covers only the fibula bounding box
  # (plus a pad), and a hard voxel budget caps the total size; if honoring the
  # margin would exceed the budget we coarsen the spacing and warn instead.
  MAX_LABELMAP_VOXELS = 200_000_000   # ~200 MB uint8 budget; tune as needed

  fibulaLabelmap = slicer.vtkOrientedImageData()
  slicer.vtkSlicerSegmentationsModuleLogic.GetSegmentBinaryLabelmapRepresentation(
      segmentationNode, fibulaSegmentID, fibulaLabelmap)
  originalSpacing = min(fibulaLabelmap.GetSpacing())

  # fibula bounding box in RAS (closed surface representation created above)
  fibulaPoly = vtk.vtkPolyData()
  slicer.vtkSlicerSegmentationsModuleLogic.GetSegmentClosedSurfaceRepresentation(
      segmentationNode, fibulaSegmentID, fibulaPoly)
  # restrict the grid to the region the guide base actually uses (between the
  # bounding planes) so the whole-bone extent never has to be allocated
  boundsPoly = fibulaPoly
  if clippingPlanes is not None:
    ensureExplicitCellArraysStorage(fibulaPoly)
    clipper = vtk.vtkClipClosedSurface()
    clipper.SetInputData(fibulaPoly)
    clipper.SetClippingPlanes(clippingPlanes)
    clipper.InsideOutOff()
    clipper.Update()
    if clipper.GetOutput().GetNumberOfPoints() > 0:
      boundsPoly = clipper.GetOutput()
  bounds = [0.0] * 6
  boundsPoly.GetBounds(bounds)

  pad = marginSizeMm + vesselThicknessMm + 2.0 * marginSizeMm
  extentMm = [(bounds[2 * i + 1] - bounds[2 * i]) + 2.0 * pad for i in range(3)]

  # finest isotropic spacing we can afford within the voxel budget,
  # but no finer than needed to resolve the smallest feature the effects must
  # render (margin and/or shell thickness both snap to voxels)
  affordableSpacing = (
      extentMm[0] * extentMm[1] * extentMm[2] / MAX_LABELMAP_VOXELS
  ) ** (1.0 / 3.0)
  features = [f for f in (marginSizeMm, vesselThicknessMm) if f > 0]
  desiredSpacing = (min(features) / 2.0) if features else originalSpacing
  # never coarsen below the native spacing (no benefit, only lost detail)
  desiredSpacing = min(desiredSpacing, originalSpacing)
  fineSpacing = max(desiredSpacing, affordableSpacing)

  if marginSizeMm > 0 and fineSpacing > marginSizeMm:
    logging.warning(
        f"createHollowWithMargin: margin {marginSizeMm}mm cannot be represented "
        f"within the {MAX_LABELMAP_VOXELS} voxel budget for this geometry; "
        f"using {fineSpacing:.3f}mm spacing (margin will be coarse).")

  dims = [max(1, int(np.ceil(extentMm[i] / fineSpacing))) for i in range(3)]

  # Rasterize the SMOOTH fibula closed surface directly onto the fine grid,
  # instead of nearest-neighbor upsampling the coarse binary labelmap. NN
  # upsampling cannot add detail: it bakes the original ~1mm voxel steps into
  # the fine grid as sharp flat faces, so the margined surface comes out
  # visibly staircased. Rasterizing the surface yields steps at the fine
  # spacing (sub-visible) and matches the fibula surface used elsewhere.
  origin = (bounds[0] - pad, bounds[2] - pad, bounds[4] - pad)
  resampledFibula = rasterizeClosedSurfaceOnIsotropicGrid(fibulaPoly, origin, fineSpacing, dims)

  # --- Run the Margin/Hollow effects on a temporary segmentation node whose
  # own geometry IS the fine grid. The segment editor applies its effects on a
  # single reference geometry; with no source volume that geometry is taken
  # from the segmentation node. If we edited the caller's node directly, the
  # reference geometry would be its coarse spacing (e.g. 1mm), so a sub-voxel
  # margin like 0.2mm would round to 0 voxels and silently do nothing. Editing
  # a node that holds only the fine labelmap forces the effects to resolve
  # sub-voxel features. ---
  tempSegmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
  tempSegmentationNode.CreateDefaultDisplayNodes()
  tempSegmentationNode.GetSegmentation().AddEmptySegment(hollowSegmentID, hollowSegmentID)
  slicer.vtkSlicerSegmentationsModuleLogic.SetBinaryLabelmapToSegment(
      resampledFibula, tempSegmentationNode, hollowSegmentID,
      slicer.vtkSlicerSegmentationsModuleLogic.MODE_REPLACE)

  # Pin the geometry the Margin/Hollow effects operate on to our fine ISOTROPIC
  # grid. The effects resolve their working geometry via
  # GetReferenceImageGeometryStringFromSegmentation(): if the "reference image
  # geometry" conversion parameter is set it is used, otherwise the geometry is
  # derived from DetermineCommonLabelmapGeometry(), which is not guaranteed to
  # stay isotropic. Both effects threshold an ITK SignedMaurer distance map that
  # honors the grid spacing, so an anisotropic working grid yields a shell whose
  # wall thickness varies with direction (the observed non-uniform thickness).
  # Setting the parameter to the isotropic grid forces a uniform wall.
  tempSegmentationNode.GetSegmentation().SetConversionParameter(
      slicer.vtkSegmentationConverter.GetReferenceImageGeometryParameterName(),
      slicer.vtkSegmentationConverter.SerializeImageGeometry(resampledFibula))

  # set up a standalone segment editor on the fine temporary node. We use our
  # own qMRMLSegmentEditorWidget (not the module's shared GUI editor) so that
  # deleting the temporary nodes below cannot crash Slicer by pulling them out
  # from under the live GUI editor, and so the user's editor state is left
  # untouched. The widget is created once and cached for the session (only
  # destroyed when Slicer quits) to avoid the AutoComplete-effect __del__ crash described in
  # _getReusableSegmentEditorWidget.
  segmentEditorWidget = _getReusableSegmentEditorWidget()
  segmentEditorNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentEditorNode")
  segmentEditorWidget.setMRMLSegmentEditorNode(segmentEditorNode)
  segmentEditorWidget.setSegmentationNode(tempSegmentationNode)
  segmentEditorNode.SetOverwriteMode(slicer.vtkMRMLSegmentEditorNode.OverwriteNone)
  segmentEditorNode.SetMaskMode(slicer.vtkMRMLSegmentationNode.EditAllowedEverywhere)
  segmentEditorNode.SetSourceVolumeIntensityMask(False)
  segmentEditorNode.SetSelectedSegmentID(hollowSegmentID)

  segmentEditorWidget.setCurrentSegmentID(hollowSegmentID)
  segmentEditorWidget.setActiveEffectByName("Margin")
  effect = segmentEditorWidget.activeEffect()
  effect.setParameter("MarginSizeMm", str(marginSizeMm)) # positive = grow
  effect.self().onApply()

  segmentEditorWidget.setCurrentSegmentID(hollowSegmentID)
  segmentEditorWidget.setActiveEffectByName("Hollow")
  effect = segmentEditorWidget.activeEffect()
  effect.setParameter("ShellMode", "INSIDE_SURFACE") # grown surface stays the inner wall
  effect.setParameter("ShellThicknessMm", str(vesselThicknessMm))
  effect.self().onApply()
  segmentEditorWidget.setActiveEffectByName("None")

  # Build the fine closed surface in the temporary node before copying the
  # segment back. The caller's segmentation is coarse, so the copied binary
  # labelmap of this segment may be resampled to that coarse spacing, but the
  # closed surface representation is not re-voxelized and so keeps the
  # sub-voxel margin. The caller consumes the closed surface.
  tempSegmentationNode.GetSegmentation().CreateRepresentation(
      slicer.vtkSegmentationConverter.GetSegmentationClosedSurfaceRepresentationName())

  # move the finished segment into the caller's segmentation node, replacing
  # any segment left over from a previous run
  existingHollowSegmentID = getSegmentIDWithName(hollowSegmentName, segmentationNode)
  if existingHollowSegmentID:
    seg.GetSegmentation().RemoveSegment(existingHollowSegmentID)
  seg.GetSegmentation().CopySegmentFromSegmentation(
      tempSegmentationNode.GetSegmentation(), hollowSegmentID, False)

  # cleanup: detach the reusable editor widget from the nodes it referenced
  # BEFORE removing them, so removing the temporary nodes cannot pull them out
  # from under the widget. The widget itself is intentionally kept alive (see
  # _getReusableSegmentEditorWidget): destroying it would garbage-collect its
  # AutoComplete effects, whose __del__ then dereferences an already-destroyed
  # qSlicerSegmentEditorScriptedEffect. See
  # https://github.com/Slicer/Slicer/issues/7392
  segmentEditorWidget.setActiveEffectByName("None")
  segmentEditorWidget.setSegmentationNode(None)
  segmentEditorWidget.setMRMLSegmentEditorNode(None)
  slicer.mrmlScene.RemoveNode(segmentEditorNode)
  slicer.mrmlScene.RemoveNode(tempSegmentationNode)

  return hollowSegmentID

def createAdaptedBox(X, Y, Z, name, boxX, boxZ, referenceZ, highResolution = True):
  # the -Y/2 face (the rectanglet) is sheared along boxY so it contains both boxX
  # and referenceZ. The component of referenceZ along boxX already lies on that face,
  # so only its components along boxY and boxZ set the shear. Using the full angle
  # between boxZ and referenceZ is wrong when the plane is tilted around boxY
  boxY = np.cross(boxZ, boxX)
  referenceZOverBoxY = referenceZ @ boxY
  delta = Z*abs(referenceZOverBoxY)/(referenceZ @ boxZ)

  points = []
  if referenceZOverBoxY < 0:
    points.append(np.array([X/2, Y/2 - delta, Z/2,], dtype=float))
    points.append(np.array([X/2, Y/2, -Z/2,], dtype=float))
    points.append(np.array([X/2, -Y/2, -Z/2,], dtype=float))
    points.append(np.array([X/2, -Y/2 - delta, Z/2,], dtype=float))
    
    points.append(np.array([-X/2, Y/2 - delta, Z/2,], dtype=float))
    points.append(np.array([-X/2, -Y/2 - delta, Z/2,], dtype=float))
    points.append(np.array([-X/2, -Y/2, -Z/2,], dtype=float))
    points.append(np.array([-X/2, Y/2, -Z/2,], dtype=float))
  
  else:
    points.append(np.array([X/2, Y/2, Z/2,], dtype=float))
    points.append(np.array([X/2, Y/2 - delta, -Z/2,], dtype=float))
    points.append(np.array([X/2, -Y/2 - delta, -Z/2,], dtype=float))
    points.append(np.array([X/2, -Y/2, Z/2,], dtype=float))

    points.append(np.array([-X/2, Y/2, Z/2,], dtype=float))
    points.append(np.array([-X/2, -Y/2, Z/2,], dtype=float))
    points.append(np.array([-X/2, -Y/2 - delta, -Z/2,], dtype=float))
    points.append(np.array([-X/2, Y/2 - delta, -Z/2,], dtype=float))


  points_vtk = vtk.vtkPoints()
  pointID = 0

  for i in range(len(points)):
    points_vtk.InsertNextPoint(points[i])
    pointID += 1

  cellArray = vtk.vtkCellArray()

  facesPointsIDs = []
  #X/2 Constant
  facesPointsIDs.append([0,1,2,3])
  #-X/2 face
  facesPointsIDs.append([4,5,6,7])
  #-Z/2 constant face
  facesPointsIDs.append([7,6,2,1])
  #Z/2 constant face
  facesPointsIDs.append([0,3,5,4])
  #Y/2 constant face
  facesPointsIDs.append([0,4,7,1])
  #-Y/2 constant face
  facesPointsIDs.append([6,5,3,2])

  for pointIDs in facesPointsIDs:
    polygon = vtk.vtkPolygon()
    polygon.GetPointIds().SetNumberOfIds(len(pointIDs))
    for i in range(len(pointIDs)):
        polygon.GetPointIds().SetId(i, pointIDs[i])
    cellArray.InsertNextCell(polygon)
  
  polydata = vtk.vtkPolyData()
  polydata.SetPoints(points_vtk)
  polydata.SetPolys(cellArray)

  # remove duplicate points
  cleanFilter = vtk.vtkCleanPolyData()
  cleanFilter.SetInputData(polydata)
  cleanFilter.Update()

  triangleFilter = vtk.vtkTriangleFilter()
  triangleFilter.SetInputData(cleanFilter.GetOutput())
  triangleFilter.Update()

  normalsFilter = vtk.vtkPolyDataNormals()
  normalsFilter.SetInputData(triangleFilter.GetOutput())
  normalsFilter.AutoOrientNormalsOn()
  normalsFilter.Update()


  maximumEdgeLengthMm = 1
  adaptiveSubdivisionFilter = vtk.vtkAdaptiveSubdivisionFilter()
  adaptiveSubdivisionFilter.SetInputConnection(normalsFilter.GetOutputPort())
  adaptiveSubdivisionFilter.SetMaximumEdgeLength(maximumEdgeLengthMm)
  adaptiveSubdivisionFilter.SetMaximumTriangleArea(adaptiveSubdivisionFilter.GetMaximumTriangleAreaMaxValue()) # set to infinity


  adaptedBoxModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
  adaptedBoxModel.SetName(slicer.mrmlScene.GetUniqueNameByString(name))
  adaptedBoxModel.CreateDefaultDisplayNodes()

  if highResolution:
    adaptedBoxModel.SetPolyDataConnection(adaptiveSubdivisionFilter.GetOutputPort())
  else:
    adaptedBoxModel.SetPolyDataConnection(normalsFilter.GetOutput())
  

  boxLowerFacePointIds = [6,5,3,2]
  rect_points_vtk = vtk.vtkPoints()
  for point_id in boxLowerFacePointIds:
    rect_points_vtk.InsertNextPoint(points_vtk.GetPoint(point_id))

  rectCellArray = vtk.vtkCellArray()
  rect_polygon = vtk.vtkPolygon()
  rect_polygon.GetPointIds().SetNumberOfIds(3)
  rect_polygon.GetPointIds().SetId(0, 0)
  rect_polygon.GetPointIds().SetId(1, 1)
  rect_polygon.GetPointIds().SetId(2, 3)
  rectCellArray.InsertNextCell(rect_polygon)
  rect_polygon = vtk.vtkPolygon()
  rect_polygon.GetPointIds().SetNumberOfIds(3)
  rect_polygon.GetPointIds().SetId(0, 3)
  rect_polygon.GetPointIds().SetId(1, 1)
  rect_polygon.GetPointIds().SetId(2, 2)
  rectCellArray.InsertNextCell(rect_polygon)

  rectpolydata = vtk.vtkPolyData()
  rectpolydata.SetPoints(rect_points_vtk)
  rectpolydata.SetPolys(rectCellArray)

  rectangletModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
  rectangletModel.SetName(slicer.mrmlScene.GetUniqueNameByString(name + "_rectanglet"))
  rectangletModel.CreateDefaultDisplayNodes()
  rectangletModel.SetAndObservePolyData(rectpolydata)


  return adaptedBoxModel, rectangletModel




def build_surface_locator(surface_polydata):
  """Call once; reuse the locator across many collision checks."""
  obb_tree = vtk.vtkOBBTree()
  obb_tree.SetDataSet(surface_polydata)
  obb_tree.BuildLocator()
  return obb_tree

def rectangles_edges(rect_polydata):
  """Return (p1, p2) for each edge in the rectangle, works for both line and polygon cells."""
  extract = vtk.vtkExtractEdges()
  extract.SetInputData(rect_polydata)
  extract.Update()
  edge_poly = extract.GetOutput()
  lines = edge_poly.GetLines()
  pts = edge_poly.GetPoints()
  lines.InitTraversal()
  id_list = vtk.vtkIdList()
  edges = []
  while lines.GetNextCell(id_list):
    p1 = pts.GetPoint(id_list.GetId(0))
    p2 = pts.GetPoint(id_list.GetId(1))
    edges.append((p1, p2))
  return edges

def has_collision(rect_polydata_original, rect_matrix, surface_polydata, obb_tree):
  # transform filter
  transformFilter = vtk.vtkTransformPolyDataFilter()
  transformFilter.SetInputData(rect_polydata_original)
  transformFilter.SetTransform(rect_matrix)
  transformFilter.Update()
  rect_polydata = transformFilter.GetOutput()
  
  # 0. Quick bounding-box rejection (microseconds)
  r_bounds = rect_polydata.GetBounds()
  s_bounds = surface_polydata.GetBounds()
  for axis in range(3):
    if r_bounds[2*axis+1] < s_bounds[2*axis] or r_bounds[2*axis] > s_bounds[2*axis+1]:
      return False   # no overlap on this axis → no collision

  # 1. Edge-intersection test (each edge is O(log N) with OBBTree)
  hit_pts = vtk.vtkPoints()
  for p1, p2 in rectangles_edges(rect_polydata):
    if obb_tree.IntersectWithLine(p1, p2, hit_pts, None) > 0:
      return True

  # 2. Check if any rectangle vertex is *inside* the closed surface
  #    (handles case where rectangle is fully contained)
  enc = vtk.vtkSelectEnclosedPoints()
  enc.SetInputData(rect_polydata)
  enc.SetSurfaceData(surface_polydata)
  enc.CheckSurfaceOff()   # skip surface-integrity check for speed
  enc.Update()
  pts = rect_polydata.GetPoints()
  for i in range(pts.GetNumberOfPoints()):
    if enc.IsInside(i):
      return True

  return False

def countComponentsInPolyData(polydata):
  connectivityFilter = vtk.vtkConnectivityFilter()
  connectivityFilter.SetInputDataObject(0, polydata)
  connectivityFilter.Update()
  return connectivityFilter.GetNumberOfExtractedRegions()

def extractEachRegionAsAModel(polydata, baseName):
  connectivityFilter = vtk.vtkConnectivityFilter()
  connectivityFilter.SetInputDataObject(0, polydata)
  connectivityFilter.SetExtractionModeToAllRegions()
  connectivityFilter.ColorRegionsOn()
  connectivityFilter.Update()
  numberOfRegions = connectivityFilter.GetNumberOfExtractedRegions()

  regionModels = []
  for i in range(numberOfRegions):
    threshold = vtk.vtkThreshold()
    threshold.SetInputConnection(connectivityFilter.GetOutputPort())
    threshold.SetLowerThreshold(i-0.1)
    threshold.SetUpperThreshold(i+0.1)
    
    threshold.Update()

    geometryFilter = vtk.vtkGeometryFilter()
    geometryFilter.SetInputConnection(threshold.GetOutputPort())
    geometryFilter.Update()

    regionPolyData = geometryFilter.GetOutput()

    regionModel = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
    regionModel.SetName(slicer.mrmlScene.GetUniqueNameByString(f"{baseName}_region_{i}"))
    regionModel.CreateDefaultDisplayNodes()
    regionModel.SetAndObservePolyData(regionPolyData)

    regionModels.append(regionModel)

  return regionModels



import vtk

def _importMatplotlibTextPath():
    # matplotlib is not bundled with Slicer and is only needed for the text
    # labels of the surgical guides, so it is imported (and installed) on first
    # use: importing it at module load time would prevent the whole extension
    # from loading on installs that do not have it
    try:
      from matplotlib.textpath import TextPath
      from matplotlib.font_manager import FontProperties
    except ImportError:
      logging.info("matplotlib is needed to create the text labels, installing it")
      slicer.util.pip_install("matplotlib")
      from matplotlib.textpath import TextPath
      from matplotlib.font_manager import FontProperties
    return TextPath, FontProperties

def text_to_polydata(text, ttf_path, size=10.0):
    TextPath, FontProperties = _importMatplotlibTextPath()

    fp = FontProperties(fname=ttf_path)
    # to_polygons() flattens the curves into line segments per closed contour
    tp = TextPath((0, 0), text, size=size, prop=fp)

    points = vtk.vtkPoints()
    lines  = vtk.vtkCellArray()

    for contour in tp.to_polygons(closed_only=True):
        # to_polygons() repeats the first point at the end of each contour; skip
        # it so closing the loop below does not create a zero-length segment
        # (zero-length segments extrude into zero-area triangles that break the
        # boolean operations of the surgical guides)
        if np.allclose(contour[0], contour[-1]):
            contour = contour[:-1]
        n = len(contour)
        if n < 3:
            continue
        start = points.GetNumberOfPoints()
        for x, y in contour:
            points.InsertNextPoint(x, y, 0.0)
        # closed polyline loop
        lines.InsertNextCell(n + 1)
        for i in range(n):
            lines.InsertCellPoint(start + i)
        lines.InsertCellPoint(start)  # close it

    loops = vtk.vtkPolyData()
    loops.SetPoints(points)
    loops.SetLines(lines)

    tri = vtk.vtkContourTriangulator()
    tri.SetInputData(loops)
    tri.Update()
    return tri.GetOutput()   # filled vtkPolyData, holes respected
