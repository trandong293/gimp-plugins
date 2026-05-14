#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# prepare:
# cp py3-slice.py ~/.config/GIMP/3.2/plug-ins/py3-slice/
# chmod u+x ~/.config/GIMP/3.2/plug-ins/py3-slice/py3-slice.py
# use:
# gimp -i -d --batch-interpreter py3-slice -b "image.jpg out/ 5 5" --quit


import sys

import gi
from gi.repository import Gio

gi.require_version("Gimp", "3.0")
from gi.repository import Gimp  # noqa: E402

plug_in_proc = "py3-slice"


class BatchSlicePlugIn(Gimp.PlugIn):
    def do_query_procedures(self):
        return [plug_in_proc]

    def set_i18n(self):
        return False

    def do_create_procedure(self, name):
        procedure = Gimp.BatchProcedure.new(
            self, name, "Python 3 Batch Slice", Gimp.PDBProcType.PLUGIN, self.run, None
        )

        procedure.set_menu_label("I dont understand")

        return procedure

    def run(
        self,
        procedure: Gimp.Procedure,
        run_mode: Gimp.RunMode,
        text: str,  # "input_file output_dir vertical_num horizontal_num"
        config: Gimp.ProcedureConfig,
        run_data,
    ):
        input_path, output_dir, ver_num, hor_num = text.split(" ")
        ver_num = int(ver_num)
        hor_num = int(hor_num)

        # load image
        file_in = Gio.File.new_for_path(input_path)
        file_load_proc: Gimp.Procedure = Gimp.get_pdb().lookup_procedure(
            "gimp-file-load"
        )
        config = file_load_proc.create_config()
        config.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
        config.set_property("file", file_in)
        image: Gimp.Image = file_load_proc.run(config).index(1)

        # add guides
        ver_size = int(image.get_height() / ver_num)
        hor_size = int(image.get_width() / hor_num)
        for i in range(ver_num):
            image.add_vguide(i * ver_size)
        for i in range(hor_num):
            image.add_hguide(i * hor_size)

        # slice using guides
        drawables = image.get_layers()
        guillotine_proc: Gimp.Procedure = Gimp.get_pdb().lookup_procedure(
            "plug-in-guillotine"
        )
        config = guillotine_proc.create_config()
        config.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
        config.set_property("image", image)
        config.set_core_object_array("drawables", drawables)
        slices: list[Gimp.Image] = guillotine_proc.run(config).get_core_object_array(1)

        image.delete()

        # save slices
        for i, image in enumerate(slices):
            fname, fext = input_path.split(".", 1)  # sl.get_name() as alternatives
            file_out = Gio.File.new_for_path(
                "%s/%s_%i.%s" % (output_dir, fname, i, fext)
            )
            drawables = image.get_layers()

            file_save_proc: Gimp.Procedure = Gimp.get_pdb().lookup_procedure(
                "gimp-file-save"
            )
            config = file_save_proc.create_config()
            config.set_property("run-mode", Gimp.RunMode.NONINTERACTIVE)
            config.set_property("image", image)
            config.set_property("file", file_out)
            file_save_proc.run(config)
            image.delete()

        return procedure.new_return_values(Gimp.PDBStatusType.SUCCESS, None)


Gimp.main(BatchSlicePlugIn.__gtype__, sys.argv)
