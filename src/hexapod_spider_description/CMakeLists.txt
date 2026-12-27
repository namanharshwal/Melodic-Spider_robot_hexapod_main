cmake_minimum_required(VERSION 2.8.3)
project(hexapod_spider_description)

find_package(catkin REQUIRED)

catkin_package()

foreach(dir config launch meshes rviz urdf)
  install(DIRECTORY ${dir}/
    DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}/${dir})
endforeach()
